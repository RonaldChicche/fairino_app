# El correo que recibe los avisos se suscribe a mano: este repositorio es público.
resource "aws_sns_topic" "alerts" {
  name = "${local.name}-alerts"
}
