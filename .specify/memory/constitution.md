<!--
SYNC IMPACT REPORT: Constitution v1.0.0 (Initial Creation)
- Version change: TEMPLATE → 1.0.0
- Created principles: 
  * I. Library-First Architecture
  * II. CLI Interface Contract
  * III. Test-First Development (NON-NEGOTIABLE)
  * IV. Performance & Reliability
  * V. Documentation & Simplicity
- Added sections: Quality Standards, Development Workflow
- Templates requiring updates: All files - initial constitution creation
- Follow-up TODOs: None
-->

# To Markdown Constitution

## Core Principles

### I. Library-First Architecture
Every feature MUST be built as a standalone, reusable library before being integrated.
Libraries MUST be self-contained, independently testable, and clearly documented.
No organizational-only libraries - each library MUST solve a specific technical problem.

### II. CLI Interface Contract
Every library MUST expose its functionality through a command-line interface.
Text I/O protocol: stdin/args → stdout, errors → stderr. All tools MUST support both
JSON and human-readable output formats for interoperability and automation.

### III. Test-First Development (NON-NEGOTIABLE)
TDD is mandatory: Tests MUST be written and approved before implementation begins.
Red-Green-Refactor cycle MUST be strictly enforced. All features MUST have failing
tests before any code is written to make them pass.

### IV. Performance & Reliability
Tools MUST handle large inputs efficiently (>1MB files without performance degradation).
Error handling MUST be comprehensive with clear error messages and exit codes.
All operations MUST be deterministic and produce consistent output.

### V. Documentation & Simplicity
Code MUST be self-documenting through clear naming and structure.
Features MUST start simple and grow only when needed (YAGNI principle).
Public APIs MUST be documented with examples and edge cases covered.

## Quality Standards

All code MUST pass automated linting and formatting checks.
Test coverage MUST be maintained at minimum 90% for all library code.
Breaking changes MUST follow semantic versioning (MAJOR.MINOR.PATCH).
All dependencies MUST be minimal and justified.

## Development Workflow

All changes MUST go through the spec-driven development process:
spec.md → plan.md → tasks.md → implementation.
Code reviews MUST verify compliance with all constitutional principles.
No feature MUST be merged without complete test coverage.

## Governance

This constitution supersedes all other development practices and policies.
All pull requests and code reviews MUST verify compliance with these principles.
Complexity deviations MUST be justified and documented in the plan.md.
Amendments require team consensus, documentation, and migration plan.

**Version**: 1.0.0 | **Ratified**: 2025-09-22 | **Last Amended**: 2025-09-22