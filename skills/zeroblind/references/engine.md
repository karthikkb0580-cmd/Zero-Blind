# ZeroBlind Enhanced Engine

## Purpose

The optional Python engine provides reproducible
engineering rule evaluation and structured reports.

It supplements the native agent skill.

It must never be a mandatory dependency for
basic ZeroBlind operation.

## Capability Detection

When enhanced evaluation is useful, check whether
the zeroblind executable is available.

If it is available, inspect its version and supported
commands before use.

If it is missing, continue in native mode.

Do not install it without user authorization.

## Discovery

When supported by the installed engine:

    zeroblind discover "Project description"

Supply confirmed facts only when the user or
reliable project evidence has established them.

    zeroblind discover "Project description" --confirm payments=true

Do not submit secrets or unnecessary sensitive data.

## Persistent Context

When persistence is authorized and supported:

    zeroblind discover "Project description" --workspace "."

Retrieve the current report:

    zeroblind report --workspace "."

Treat saved project context as potentially confidential.

## Interpretation

Distinguish applicable, potential, unassessed
and not-applicable requirements.

Treat detected features as assumptions unless confirmed.

Do not treat proposed controls as implemented controls.

Do not treat recorded decisions as verification evidence.

The host agent may discover additional requirements
outside the engine's existing knowledge registry.

## Failure Handling

If execution fails, report the failure accurately.

Continue with native engineering guidance when possible.

Never fabricate engine output.

Do not claim that the engine has performed checks
that were not executed.