"""Pytest plugin for known-defect tests: marker, failure prefix, Allure label and run summary."""

import re
from collections.abc import Collection, Generator, Iterable

import allure
import pytest
from xdist import is_xdist_worker

_MARKER = "known_bug"
_BUG_ID_PATTERN = re.compile(r"BUG-\d+")
_BUG_ID_STASH_KEY = pytest.StashKey[str]()
# Set on a marked test's call report when the call failed as its known defect or passed.
_KNOWN_DEFECT_PROPERTY = "known_defect"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        f"{_MARKER}(bug_id): the test asserts the correct behaviour for the known defect "
        "bug_id (BUG-<digits>, see BUGS.md) and fails until it is fixed",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    bug_id = _bug_id(item)
    if bug_id is not None:
        item.stash[_BUG_ID_STASH_KEY] = bug_id
        allure.dynamic.label(_MARKER, bug_id)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    bug_id = item.stash.get(_BUG_ID_STASH_KEY, None) if call.when == "call" else None
    if bug_id is None:
        return (yield)
    known_defect_failure = _known_defect_failure(call.excinfo, bug_id)
    if known_defect_failure is not None:
        call.excinfo = known_defect_failure
    report = yield
    if known_defect_failure is not None or report.passed:
        report.user_properties.append((_KNOWN_DEFECT_PROPERTY, bug_id))
    return report


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_sessionfinish(session: pytest.Session) -> Generator[None, None, None]:
    yield
    terminal = session.config.pluginmanager.get_plugin("terminalreporter")
    if terminal is not None and not is_xdist_worker(session):
        terminal.write_line(
            _run_summary(
                failed_reports=terminal.stats.get("failed", []),
                error_count=len(terminal.stats.get("error", [])),
                passed_reports=terminal.stats.get("passed", []),
            )
        )


def _bug_id(item: pytest.Item) -> str | None:
    """Return the test's bug ID, or None if it has no marker; fail the test on a malformed one."""
    marker = item.get_closest_marker(_MARKER)
    if marker is None:
        return None
    bug_id = marker.args[0] if len(marker.args) == 1 and not marker.kwargs else None
    if not isinstance(bug_id, str) or _BUG_ID_PATTERN.fullmatch(bug_id) is None:
        arguments = [
            *map(repr, marker.args),
            *(f"{name}={value!r}" for name, value in marker.kwargs.items()),
        ]
        pytest.fail(
            f"The {_MARKER} marker on {item.name} takes one bug ID of the form BUG-<digits>, "
            f"got {_MARKER}({', '.join(arguments)})",
            pytrace=False,
        )
    return bug_id


def _known_defect_failure(
    excinfo: pytest.ExceptionInfo[BaseException] | None, bug_id: str
) -> pytest.ExceptionInfo[AssertionError] | None:
    """Return the call's failure with the bug ID leading its message, or None if not the defect."""
    # The known defect is a failed assertion, Allure's failed; any other error is unexpected.
    if excinfo is None or not excinfo.errisinstance((AssertionError, pytest.fail.Exception)):
        return None
    # allurerc.yaml's "Product defects" matcher mirrors this AssertionError type and BUG-n prefix.
    failure = AssertionError(f"{bug_id}: {excinfo.value}").with_traceback(excinfo.tb)
    return pytest.ExceptionInfo.from_exception(failure)


def _run_summary(
    *,
    failed_reports: Collection[pytest.TestReport],
    error_count: int,
    passed_reports: Iterable[pytest.TestReport],
) -> str:
    """Return the run's one-line summary from its failed and passed call reports and error count."""
    failures = len(failed_reports) + error_count
    known_defects = _bug_ids(failed_reports)
    known_defects_clause = (
        f": known defects {', '.join(sorted(set(known_defects)))}" if known_defects else ""
    )
    summary = (
        f"{failures} failed{known_defects_clause}. "
        f"Unexpected failures: {failures - len(known_defects)}"
    )
    fixed_defects = sorted(set(_bug_ids(passed_reports)) - set(known_defects))
    if fixed_defects:
        summary += f". Fixed defects: {', '.join(fixed_defects)} (remove the {_MARKER} marker)"
    return summary


def _bug_ids(reports: Iterable[pytest.TestReport]) -> list[str]:
    return [
        str(value)
        for report in reports
        for name, value in report.user_properties
        if name == _KNOWN_DEFECT_PROPERTY
    ]
