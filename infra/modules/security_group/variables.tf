variable "project_name" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "my_ip" {
  type        = string
  description = "Your public IP in CIDR form, e.g. 49.36.12.5/32"
}
