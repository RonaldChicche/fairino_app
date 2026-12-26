# Solo los nombres. El valor lo escribe seed.sh o una persona, y nunca pasa por el estado (D59).
resource "aws_ssm_parameter" "secret" {
  for_each = {
    admin-password        = "Primer acceso al panel de administración"
    operator-pin          = "PIN de la pantalla del operador"
    resend-api-key        = "Envío de correos (D48)"
    resend-webhook-secret = "Avisos de correos rebotados (D48)"
  }
  name             = "/${local.name}/${each.key}"
  description      = each.value
  type             = "SecureString"
  value_wo         = "pendiente"
  value_wo_version = 1
}
