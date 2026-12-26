#!/usr/bin/env bash
# Construye la imagen del render y la sube. Después hay que poner la etiqueta en <ambiente>.tfvars y aplicar.
#   infra/image.sh dev
set -euo pipefail
cd "$(dirname "$0")/.."
env="${1:?ambiente: dev o prod}"
[[ -z "$(git status --porcelain edge/src/edge/render infra/render.Dockerfile)" ]] || { echo "Hay cambios sin commit en el render" >&2; exit 1; }
tag="$(git log -1 --format=%h -- edge/src/edge/render infra/render.Dockerfile)"
repo="$(infra/tf.sh "$env" output -raw render_repository)"
docker build --platform linux/arm64 --provenance=false -f infra/render.Dockerfile -t "$repo:$tag" edge/src
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin "${repo%%/*}"
docker push "$repo:$tag"
echo "render_image_tag = \"$tag\""
