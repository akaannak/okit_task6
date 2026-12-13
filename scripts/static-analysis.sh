set -euo pipefail

report=static-analysis-report.md
output=$(mktemp)
trap 'rm -f -- "$output"' EXIT
status=0

printf '# Результаты статического анализа и тестирования\n' > "$report"

run_check() {
    local title=$1 exit_code=0
    shift
    printf '\n== %s ==\n' "$title"
    if "$@" > "$output" 2>&1; then
        exit_code=0
    else
        exit_code=$?
        status=1
    fi

    cat "$output"
    printf 'Код выхода %s\n' "$exit_code"
    {
        printf '\n## %s\n\n' "$title"
        printf 'Команда `%s`\n\nКод выхода **%s**\n\n' "$*" "$exit_code"
        if [[ -s "$output" ]]; then
            sed 's/^/    /' "$output"
        else
            printf '_Консольный вывод отсутствует._\n'
        fi
    } >> "$report"
}

run_check '1. Black' black --check --diff src tests vulture_whitelist.py
run_check '2. Flake8' flake8 src --extend-ignore=CCR001
run_check '3. Когнитивная сложность' flake8 src --select=CCR001 --max-cognitive-complexity=7
run_check '4. Pyrefly' pyrefly check --config pyrefly.toml
run_check '5. Vulture' vulture src vulture_whitelist.py
run_check '6. Bandit' bandit -r src --baseline bandit-baseline.json
run_check '7. Pytest' python -m pytest -q

exit "$status"
