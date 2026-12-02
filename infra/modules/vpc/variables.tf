variable "project_name" {
  type        = string
  description = "Prefix used to name/tag resources"
}

variable "vpc_cidr" {
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  type        = string
  default     = "10.0.1.0/24"
}

variable "availability_zone" {
  type        = string
  description = "AZ to put the public subnet in, e.g. ap-south-1a"
}
