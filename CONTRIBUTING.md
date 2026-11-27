# How we work with Git (proposal D-007)

## Once
    git clone https://github.com/wasembkriya/ai-accelerator-thermal-control
    cd ai-accelerator-thermal-control
    python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pytest                                                # every test must pass

## Every change
    git checkout main && git pull
    git checkout -b role2/pi-controller                   # <role>/<short-topic>
    # edit, then run: pytest
    git add <files> && git commit -m "Role 2: add PI controller with anti-windup"
    git push -u origin role2/pi-controller
Open a pull request into `main` on GitHub.

## Pull request rules
- One topic per PR. Small and often beats one big PR at the end.
- Tests must be green (GitHub Actions runs them automatically).
- One teammate reviews before merge. Suggested pairs: Role 1 + Role 6 (model and validation),
  Role 3 + Role 4 (observer and residual), Role 2 + Role 5 (controllers and simulator).
- Edit only your own role's files. For anyone else's, ask the owner or open the PR for them to review.
- A change to an interface in PROJECT_SPEC.md §4–6 needs the team's OK and a DECISIONS.md entry first.
- Add tests for what you build, next to your code (`test_*.py`).
- Note in the PR where AI tools helped; you must be able to explain every line.

## Never
- Push straight to `main`.
- Commit course PDFs, `.venv/`, or large raw data.
