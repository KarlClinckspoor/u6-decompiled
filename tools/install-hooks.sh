#!/bin/sh
# Installs the repository's git hooks: .git/hooks/pre-push runs tools/prepush.sh (the gate, and a
# few sessions against their goldens) before every push. Run once per clone:
#     sh tools/install-hooks.sh
set -e
top=$(git rev-parse --show-toplevel)
hooks=$(git rev-parse --git-path hooks)
mkdir -p "$hooks"
cat > "$hooks/pre-push" <<'EOF'
#!/bin/sh
# installed by tools/install-hooks.sh: the gate and a few sessions against their goldens
exec sh "$(git rev-parse --show-toplevel)/tools/prepush.sh"
EOF
chmod +x "$hooks/pre-push"
echo "installed $hooks/pre-push (tools/prepush.sh; git push --no-verify skips it)"
