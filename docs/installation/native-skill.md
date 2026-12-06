# Install ZeroBlind

ZeroBlind is a native Agent Skill with an optional
Python intelligence engine.

## Native Installation

After the skill has been published:

    npx skills add karthikkb0580-cmd/Zero-Blind --skill zeroblind

Select a compatible coding agent.

The native skill does not require Python.

## Local Development Installation

From the repository root:

    npx skills add . --list

Install the local skill into a compatible agent:

    npx skills add . --skill zeroblind

## Usage

Ask your coding agent to use ZeroBlind for
software engineering tasks.

Example:

    Use ZeroBlind to design and build a secure application.

## Enhanced Engine

The optional Python engine is maintained in the
ZeroBlind source repository.

From a trusted local repository checkout with
a compatible Python environment:

    python -m pip install .

The enhanced engine must be installed separately.

The skill does not automatically download or
execute the engine.

## Verification Status

Installation and agent compatibility must be
tested before a release is declared stable.