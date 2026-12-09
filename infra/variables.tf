variable "purchase_option" {
  description = "How the instance is bought. On demand is only the reserve of ADR 0011."
  type        = string
  default     = "spot"

  validation {
    condition     = contains(["spot", "on-demand"], var.purchase_option)
    error_message = "purchase_option must be spot or on-demand."
  }
}

variable "instance_type" {
  description = "Instance type of the c7a family, sent by the cost command so that the estimate and the instance agree."
  type        = string

  validation {
    condition     = startswith(var.instance_type, "c7a.")
    error_message = "instance_type must belong to the c7a family of ADR 0011."
  }
}

variable "availability_zone" {
  description = "Zone of us-east-1, chosen by the command line from the current spot prices."
  type        = string

  validation {
    condition     = startswith(var.availability_zone, "us-east-1")
    error_message = "availability_zone must belong to us-east-1."
  }
}

variable "geometry_dir" {
  description = "Local folder with geometry.json and the STL files of both modes."
  type        = string
}

variable "jobs" {
  description = "Runs executed in order by the instance, one per mode and mesh."
  type = list(object({
    mode = string
    mesh = string
  }))

  validation {
    condition = length(var.jobs) > 0 && alltrue([
      for job in var.jobs :
      contains(["CORNER_MODE", "STRAIGHT_MODE"], job.mode) && contains(["coarse", "standard", "fine"], job.mesh)
    ])
    error_message = "jobs needs at least one entry with a known mode and mesh."
  }
}

variable "git_commit" {
  description = "Commit of the case, written to case-meta.json."
  type        = string
  default     = ""

  validation {
    condition     = can(regex("^([0-9a-f]{40})?$", var.git_commit))
    error_message = "git_commit must be empty or a full commit hash."
  }
}

variable "checkpoint_seconds" {
  description = "Wall clock seconds between checkpoints. The copy to S3 adds up to a minute."
  type        = number
  default     = 600

  validation {
    condition     = var.checkpoint_seconds >= 60 && var.checkpoint_seconds <= 780
    error_message = "checkpoint_seconds must be between 60 and 780 so that at most 15 minutes can be lost."
  }
}

variable "max_runtime_hours" {
  description = "The instance shuts itself down after this long, whatever happens."
  type        = number
  default     = 8

  validation {
    condition     = var.max_runtime_hours >= 1 && var.max_runtime_hours <= 12
    error_message = "max_runtime_hours must be between 1 and 12."
  }
}

variable "volume_size_gb" {
  description = "Size of the root volume, sent by the cost command so that the estimate and the volume agree."
  type        = number

  validation {
    condition     = var.volume_size_gb >= 30 && var.volume_size_gb <= 500
    error_message = "volume_size_gb must be between 30 and 500."
  }
}

variable "ami_release" {
  description = "Pinned Amazon Linux 2023 release."
  type        = string
  default     = "2023.12.20261204"
}
