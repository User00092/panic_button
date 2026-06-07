# Contributing to Panic Button

Thank you for your interest in contributing to Panic Button! This document provides guidelines and information for contributors.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [How to Contribute](#how-to-contribute)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)

## Code of Conduct

This project adheres to a [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code. Please report unacceptable behavior to the project maintainers.

## Getting Started

1. Fork the repository on GitHub
2. Clone your fork locally:
   ```bash
      git clone https://github.com/YOUR_USERNAME/panic_button.git
         cd panic_button
            ```
            3. Add the upstream remote:
               ```bash
                  git remote add upstream https://github.com/User00092/panic_button.git
                     ```
                     4. Create a virtual environment and install dependencies:
                        ```bash
                           python -m venv venv
                              .\venv\Scripts\activate  # Windows
                                 pip install -r requirements.txt
                                    pip install -r requirements-dev.txt  # Development dependencies
                                       ```

                                       ## Development Setup

                                       ### Prerequisites

                                       - Windows 10/11
                                       - Python 3.7 or higher
                                       - Administrator privileges (recommended for hotkey testing)

                                       ### Installing Development Dependencies

                                       ```bash
                                       pip install flake8 pytest pytest-cov black isort
                                       ```

                                       ### Running Tests

                                       ```bash
                                       pytest tests/ -v --cov=helper --cov-report=term-missing
                                       ```

                                       ### Running Linting

                                       ```bash
                                       flake8 . --max-line-length=120
                                       black --check .
                                       isort --check-only .
                                       ```

                                       ## How to Contribute

                                       ### Branching Strategy

                                       - `master` - Production-ready code (protected)
                                       - `feature/your-feature-name` - New features
                                       - `bugfix/issue-number-description` - Bug fixes
                                       - `hotfix/critical-fix` - Critical production fixes
                                       - `docs/update-description` - Documentation updates

                                       ### Workflow

                                       1. Sync your fork with upstream:
                                          ```bash
                                             git fetch upstream
                                                git checkout master
                                                   git merge upstream/master
                                                      ```
                                                      2. Create a new branch:
                                                         ```bash
                                                            git checkout -b feature/your-feature-name
                                                               ```
                                                               3. Make your changes following the [Coding Standards](#coding-standards)
                                                               4. Write or update tests as appropriate
                                                               5. Commit your changes with a descriptive message
                                                               6. Push to your fork and open a Pull Request

                                                               ## Pull Request Process

                                                               1. **Update documentation** - Update README.md and any relevant docs for changes
                                                               2. **Add tests** - Ensure new functionality has test coverage
                                                               3. **Pass CI checks** - All automated checks must pass before merging
                                                               4. **Request review** - At least one maintainer review is required
                                                               5. **Squash commits** - Keep a clean commit history
                                                               6. **Link issues** - Reference any related issues in the PR description

                                                               ### PR Title Format

                                                               ```
                                                               type(scope): brief description
                                                               ```

                                                               Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

                                                               Examples:
                                                               - `feat(hotkeys): add support for function keys`
                                                               - `fix(ui): resolve window list refresh crash`
                                                               - `docs(readme): update installation instructions`

                                                               ## Coding Standards

                                                               ### Python Style

                                                               - Follow [PEP 8](https://pep8.org/) with a maximum line length of 120 characters
                                                               - Use [Black](https://black.readthedocs.io/) for code formatting
                                                               - Use [isort](https://pycqa.github.io/isort/) for import sorting
                                                               - Add docstrings to all public functions and classes
                                                               - Use type hints where appropriate

                                                               ### Commit Messages

                                                               Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

                                                               ```
                                                               feat: add hotkey conflict detection
                                                               fix: resolve crash when window handle is invalid
                                                               docs: add API documentation
                                                               chore: update dependencies
                                                               ```

                                                               ### Testing

                                                               - Write unit tests for all new functionality
                                                               - Maintain or improve code coverage
                                                               - Tests should be independent and not require GUI interaction
                                                               - Mock Windows API calls in tests

                                                               ## Reporting Bugs

                                                               Use the [Bug Report template](.github/ISSUE_TEMPLATE/bug_report.md) and include:

                                                               - A clear, descriptive title
                                                               - Steps to reproduce the issue
                                                               - Expected vs actual behavior
                                                               - System information (Windows version, Python version)
                                                               - Error messages or screenshots
                                                               - Whether administrator privileges were used

                                                               ## Suggesting Features

                                                               Use the [Feature Request template](.github/ISSUE_TEMPLATE/feature_request.md) and include:

                                                               - A clear description of the problem or need
                                                               - Your proposed solution
                                                               - Any alternatives you've considered
                                                               - Mockups or examples if applicable

                                                               ## Questions?

                                                               Open a [Discussion](https://github.com/User00092/panic_button/discussions) for questions that aren't bugs or feature requests.

                                                               Thank you for contributing!
