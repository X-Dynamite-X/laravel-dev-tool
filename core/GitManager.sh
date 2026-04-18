#!/usr/bin/env bash

set -euo pipefail

ensure_git_available() {
  if ! command -v git >/dev/null 2>&1; then
    echo "Error: git is not installed or not available in PATH."
    exit 1
  fi
}

resolve_git_target_path() {
  local input="$1"

  if [[ -d "$input" ]]; then
    echo "$input"
    return 0
  fi

  if [[ -d "$SITES_DIR/$input" ]]; then
    echo "$SITES_DIR/$input"
    return 0
  fi

  echo "Error: project path not found: $input"
  exit 1
}

ensure_git_repository() {
  local dir="$1"

  if ! git -C "$dir" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "Error: '$dir' is not a git repository."
    exit 1
  fi
}

build_clone_url_with_token() {
  local repo_url="$1"
  local token="${2:-}"

  if [[ -z "$token" ]]; then
    echo "$repo_url"
    return 0
  fi

  if [[ ! "$repo_url" =~ ^https?:// ]]; then
    echo "Error: token-based clone currently supports only http/https repository URLs."
    exit 1
  fi

  local scheme="${repo_url%%://*}"
  local rest="${repo_url#*://}"

  if [[ "$rest" == *"@"* ]]; then
    echo "$repo_url"
    return 0
  fi

  echo "${scheme}://${token}@${rest}"
}

clone_project_repo() {
  local name="$1"
  local repo_url="$2"
  local php_version="$3"
  local token="${4:-}"
  local dir="$SITES_DIR/$name"
  local clone_url=""

  ensure_git_available

  if [[ -d "$dir" ]]; then
    echo "Error: project directory already exists: $dir"
    exit 1
  fi

  mkdir -p "$SITES_DIR"
  clone_url="$(build_clone_url_with_token "$repo_url" "$token")"

  echo "Cloning '$repo_url' into '$dir'..."
  git clone "$clone_url" "$dir"

  if [[ -f "$dir/artisan" || -f "$dir/public/index.php" ]]; then
    echo "Laravel-style project detected. Linking it into Laravel Dev..."
    link_project "$name" "$dir" "$php_version"
  else
    echo "Clone completed, but Laravel entry files were not detected."
    echo "The repository was downloaded only and was not linked into Nginx automatically."
  fi
}

run_project_git_command() {
  local target="$1"
  local git_action="$2"
  local dir=""

  ensure_git_available
  dir="$(resolve_git_target_path "$target")"
  ensure_git_repository "$dir"

  case "$git_action" in
    fetch)
      git -C "$dir" fetch --all --prune
      ;;
    pull)
      git -C "$dir" pull --ff-only
      ;;
    push)
      git -C "$dir" push
      ;;
    status)
      git -C "$dir" status --short --branch
      ;;
    *)
      echo "Error: unsupported git action '$git_action'."
      exit 1
      ;;
  esac
}
