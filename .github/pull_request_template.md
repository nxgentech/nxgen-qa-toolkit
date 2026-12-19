## Summary

Describe the change and why it is needed.

## Type of Change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Refactor / maintenance
- [ ] Test coverage improvement

## Verification Checklist

- [ ] `ruff check src tests` passes
- [ ] `ruff format --check src tests` passes
- [ ] `pytest --cov=nxgen_qa --cov-branch` passes (report actual measured coverage)
- [ ] No hardcoded credentials or proprietary dependencies
- [ ] Synthetic data only in tests and examples
- [ ] Documentation updated as needed
