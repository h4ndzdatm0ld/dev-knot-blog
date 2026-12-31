#
# variables
###

variable "blog_domain" {
  default = "dev-knot.com"
  type    = string
}

variable "repository" {
  default = "https://github.com/h4ndzdatm0ld/dev-knot-blog"
  type    = string
}

variable "blog_name" {
  default = "Dev-Knot-Blog"
  type    = string
}

variable "hugo_version" {
  description = "The version of Hugo to use"
  type        = string
  default     = "0.112.7"  // replace with the version you want
}

variable "gh_access_token" {
  type = string
}

# Set only in an explicitly reviewed retirement run. The AWS provider refuses
# credentials belonging to any other account when this variable is supplied.
variable "retirement_expected_account_id" {
  description = "Independently verified AWS account ID for retirement; never commit an actual ID."
  type        = string
  default     = ""
  validation {
    condition     = var.retirement_expected_account_id == "" || can(regex("^[0-9]{12}$", var.retirement_expected_account_id))
    error_message = "Expected a 12-digit AWS account ID or an empty string."
  }
}
