variable "env" {
  type = string
  validation {
    condition     = contains(["dev", "prod"], var.env)
    error_message = "El ambiente es dev o prod."
  }
}

variable "render_image_tag" {
  description = "Etiqueta de la imagen del render, que sube image.sh. Vacía: el render no se crea."
  type        = string
  default     = ""
}

variable "render_memory_mb" {
  description = "Lambda da procesador según la memoria: 10240 son 6 núcleos."
  type        = number
  default     = 10240
}

variable "edge_devices" {
  description = "Nombre de cada equipo que publica su estado (D58)."
  type        = set(string)
}

variable "monthly_budget_usd" {
  type    = number
  default = 10
}

variable "log_retention_days" {
  description = "Más corto que el plazo de los datos del evento (D47)."
  type        = number
  default     = 5
}
