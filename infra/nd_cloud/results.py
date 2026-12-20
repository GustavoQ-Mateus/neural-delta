import hashlib
from pathlib import Path

from nd_cloud.shell import REGION, AwsCall, aws_copy, require_operator, terraform_outputs

LOG_TAIL_LINES = 12


def show_status(aws: AwsCall) -> int:
    print(require_operator(aws)[1])
    outputs = terraform_outputs()
    bucket, instance = outputs["bucket"], outputs["instance_id"]
    reservations = aws("ec2", "describe-instances", "--filters", f"Name=instance-id,Values={instance}")
    states = [entry["State"]["Name"] for group in reservations["Reservations"] for entry in group["Instances"]]
    print(f"instance {instance}: {states[0] if states else 'gone'}")
    for prefix in ("results", "checkpoints"):
        print(f"--- {prefix}")
        listing = aws("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", f"{prefix}/")
        for entry in listing.get("Contents", []):
            print(f"{entry['LastModified']}  {entry['Size']:>13}  {entry['Key']}")
    logs = aws("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", "logs/").get("Contents", [])
    for suffix in ("log.simpleFoam", "nd-run.log"):
        matching = [entry for entry in logs if suffix in entry["Key"].rsplit("/", 1)[-1]]
        if matching:
            key = max(matching, key=lambda entry: entry["LastModified"])["Key"]
            print(f"--- {key}")
            print("\n".join(aws_copy("cp", f"s3://{bucket}/{key}", "-").splitlines()[-LOG_TAIL_LINES:]))
    return 0


def fetch(aws: AwsCall, data_directory: Path) -> int:
    print(require_operator(aws)[1])
    bucket = terraform_outputs()["bucket"]
    target = data_directory / "cfd"
    aws_copy("sync", f"s3://{bucket}/results", str(target))
    aws_copy("sync", f"s3://{bucket}/logs", str(target / "logs"))
    archives = sorted(target.glob("*/*/*/result.tar.gz"))
    if not archives:
        print("no result in the bucket yet")
        return 1
    for archive in archives:
        key = archive.relative_to(target).as_posix()
        print(f"{archive}")
        print(f"  sha256 {hashlib.sha256(archive.read_bytes()).hexdigest()}")
        print(f"  url https://{bucket}.s3.{REGION}.amazonaws.com/results/{key}")
    return 0
