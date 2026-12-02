variable "project_name" {
  type    = string
  default = "pwrecovery"
}

variable "aws_region" {
  type        = string
  description = "e.g. ap-south-1"
}

variable "availability_zone" {
  type        = string
  description = "e.g. ap-south-1a"
}

variable "my_ip" {
  type        = string
  description = "Your public IP in CIDR form, e.g. 49.36.12.5/32"
}

variable "key_pair_name" {
  type    = string
  default = "pwrecovery-key"
}

variable "instance_type" {
  type    = string
  default = "t2.micro"
}

variable "alert_email" {
  type        = string
  description = "Where CloudWatch alarm emails go"
}
