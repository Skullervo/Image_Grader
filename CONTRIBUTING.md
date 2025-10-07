# Contributing to Medical Image Quality Rater

Thank you for your interest in contributing to the Medical Image Quality Rater! This document provides guidelines for contributing to the project.

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- Docker & Docker Compose
- Basic knowledge of Django and medical imaging

### Development Setup
1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/yourusername/medical-image-rater.git
   cd medical-image-rater
   ```
3. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Copy environment configuration:
   ```bash
   cp .env.example .env
   ```
6. Run migrations:
   ```bash
   python manage.py migrate
   ```
7. Create a superuser:
   ```bash
   python manage.py createsuperuser
   ```
8. Start development server:
   ```bash
   python manage.py runserver
   ```

## 🛠️ How to Contribute

### Reporting Bugs
- Use the GitHub issue tracker
- Include steps to reproduce the bug
- Provide system information (OS, Python version, etc.)
- Include relevant error messages or screenshots

### Suggesting Features
- Open an issue with the "feature request" label
- Clearly describe the proposed functionality
- Explain the use case and benefits
- Consider medical imaging standards and best practices

### Code Contributions

#### Branching Strategy
- `main` - Production-ready code
- `develop` - Integration branch for features
- `feature/feature-name` - Individual features
- `bugfix/bug-description` - Bug fixes
- `hotfix/critical-fix` - Critical production fixes

#### Pull Request Process
1. Create a feature branch from `develop`:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/your-feature-name
   ```
2. Make your changes following the coding standards
3. Write or update tests as needed
4. Update documentation if necessary
5. Test your changes thoroughly
6. Commit with clear, descriptive messages
7. Push to your fork and create a pull request

#### Coding Standards
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings for functions and classes
- Comment complex logic, especially medical imaging algorithms
- Keep functions focused and small
- Use type hints where appropriate

#### Testing
- Write unit tests for new functionality
- Ensure all existing tests pass
- Test Docker builds and deployments
- Test with different DICOM datasets when possible

#### Documentation
- Update README.md for significant changes
- Update DOCKER.md for deployment changes
- Add inline comments for complex medical imaging logic
- Update API documentation for endpoint changes

## 🏥 Medical Imaging Considerations

When working with medical imaging features:
- Ensure DICOM compliance
- Maintain precision in Hounsfield Unit calculations
- Consider different imaging modalities (CBCT, CT, etc.)
- Respect patient privacy and data security
- Follow medical imaging best practices

## 📝 Commit Message Guidelines

Use clear, descriptive commit messages:
```
type(scope): short description

Longer description if needed

Fixes #issue-number
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (no logic changes)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Examples:
```
feat(viewer): add HU windowing controls
fix(auth): resolve login redirect issue
docs(docker): update WSL setup instructions
```

## 🔒 Security

- Never commit sensitive data (passwords, API keys, medical data)
- Use environment variables for configuration
- Follow security best practices for web applications
- Report security issues privately to maintainers

## 📋 Code Review Process

All pull requests require review:
1. Automated tests must pass
2. Code review by at least one maintainer
3. Documentation review if applicable
4. Manual testing of functionality
5. Security review for sensitive changes

## 🌍 Community Guidelines

- Be respectful and inclusive
- Help others learn and contribute
- Focus on constructive feedback
- Consider diverse perspectives and use cases
- Maintain professional communication

## 📞 Getting Help

- GitHub Discussions for general questions
- GitHub Issues for bugs and feature requests
- Check documentation first
- Search existing issues before creating new ones

## 🎯 Project Priorities

Current focus areas:
1. **Medical Imaging Accuracy**: Ensure correct DICOM handling and HU calculations
2. **User Experience**: Improve interface and workflows
3. **Performance**: Optimize image loading and processing
4. **Documentation**: Comprehensive setup and usage guides
5. **Testing**: Expand test coverage
6. **Accessibility**: Make the platform accessible to all users

## 📈 Recognition

Contributors will be:
- Listed in the repository contributors
- Mentioned in release notes for significant contributions
- Invited to join the maintainer team for consistent contributors

Thank you for contributing to medical image quality assessment! 🏥