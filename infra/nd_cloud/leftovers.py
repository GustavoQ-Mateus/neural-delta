from nd_cloud.shell import OPERATOR_ROLE, AwsCall, require_operator

PROJECT_PREFIX = "neural-delta"
TAG_FILTER = "Name=tag:project,Values=neural-delta"
BUDGET_NAME = "neural-delta-monthly"
STATE_BUCKET_PREFIX = "neural-delta-tfstate-"
ALIVE_STATES = "Name=instance-state-name,Values=pending,running,shutting-down,stopping,stopped"
OPEN_REQUEST_STATES = "Name=state,Values=open,active"
CHECKED_BY_SERVICE = (
    ":instance/",
    ":volume/",
    ":security-group/",
    ":security-group-rule/",
    ":spot-instances-request/",
    ":network-interface/",
    "arn:aws:s3:::",
    "arn:aws:iam::",
    "arn:aws:budgets::",
)


def find_leftovers(aws: AwsCall, account: str) -> list[str]:
    instances = aws("ec2", "describe-instances", "--filters", TAG_FILTER, ALIVE_STATES)
    volumes = aws("ec2", "describe-volumes", "--filters", TAG_FILTER)
    requests = aws("ec2", "describe-spot-instance-requests", "--filters", TAG_FILTER, OPEN_REQUEST_STATES)
    groups = aws("ec2", "describe-security-groups", "--filters", TAG_FILTER)
    buckets = aws("s3api", "list-buckets")
    roles = aws("iam", "list-roles")
    profiles = aws("iam", "list-instance-profiles")
    budgets = aws("budgets", "describe-budgets", "--account-id", account)
    tagged = aws("resourcegroupstaggingapi", "get-resources", "--tag-filters", "Key=project,Values=neural-delta")
    found = [
        *(f"instance {entry['InstanceId']}" for group in instances["Reservations"] for entry in group["Instances"]),
        *(f"volume {entry['VolumeId']}" for entry in volumes["Volumes"]),
        *(f"spot request {entry['SpotInstanceRequestId']}" for entry in requests["SpotInstanceRequests"]),
        *(f"security group {entry['GroupId']}" for entry in groups["SecurityGroups"]),
        *(
            f"bucket {entry['Name']}"
            for entry in buckets["Buckets"]
            if entry["Name"].startswith(PROJECT_PREFIX) and entry["Name"] != f"{STATE_BUCKET_PREFIX}{account}"
        ),
        *(
            f"role {entry['RoleName']}"
            for entry in roles["Roles"]
            if entry["RoleName"].startswith(PROJECT_PREFIX) and entry["RoleName"] != OPERATOR_ROLE
        ),
        *(
            f"instance profile {entry['InstanceProfileName']}"
            for entry in profiles["InstanceProfiles"]
            if entry["InstanceProfileName"].startswith(PROJECT_PREFIX)
        ),
        *(
            f"budget {entry['BudgetName']}"
            for entry in budgets.get("Budgets", [])
            if entry["BudgetName"].startswith(PROJECT_PREFIX) and entry["BudgetName"] != BUDGET_NAME
        ),
        *(
            f"tagged resource {entry['ResourceARN']}"
            for entry in tagged["ResourceTagMappingList"]
            if not any(marker in entry["ResourceARN"] for marker in CHECKED_BY_SERVICE)
        ),
    ]
    return found


def report_leftovers(aws: AwsCall) -> int:
    account, line = require_operator(aws)
    print(line)
    found = find_leftovers(aws, account)
    if not found:
        print(f"nothing left besides the state bucket, the budget {BUDGET_NAME}, the {OPERATOR_ROLE} role and boundary")
        return 0
    print("still active:")
    for entry in found:
        print(f"  {entry}")
    return 1
