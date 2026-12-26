#!/usr/bin/env bash
# Crea las credenciales de prueba y las guarda en Parameter Store. No las muestra (D42).
#   infra/seed.sh dev
# Para verlas, en tu terminal: infra/seed.sh dev show
set -euo pipefail
env="${1:?ambiente: dev o prod}"; prefix="/glambot-$env"
read_value() { aws ssm get-parameter --name "$prefix/$1" --with-decryption --query Parameter.Value --output text; }

if [[ "${2:-}" == show ]]; then
  for name in admin-password operator-pin; do echo "$name: $(read_value "$name")"; done
  exit
fi

# El CLI no lee JSON desde una tubería, y como argumento la clave se vería en la lista de procesos.
tmp="$(mktemp)"; trap 'rm -f "$tmp"' EXIT

seed() {
  [[ "$(read_value "$1")" == pendiente ]] || { echo "$1 ya tenía valor: no se cambia"; return; }
  printf '{"Name":"%s","Value":"%s","Type":"SecureString","Overwrite":true}' "$prefix/$1" "$2" > "$tmp"
  aws ssm put-parameter --cli-input-json "file://$tmp" >/dev/null
  echo "$1 creado"
}
seed admin-password "$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')"
seed operator-pin "$(python3 -c 'import secrets; print(f"{secrets.randbelow(10**6):06d}")')"
