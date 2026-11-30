"""Plugin: known_bug marker, BUG-n prefix, Allure label, and the run summary with its counts."""

import re
from collections.abc import Collection, Generator, Iterable

import allure
import pytest
from xdist import is_xdist_worker

from bvnk_api.api import ApiError

_MARKER = "known_bug"
_BUG_ID_PATTERN = re.compile(r"BUG-\d+")
_BUG_ID_STASH_KEY = pytest.StashKey[str]()
# Set on a marked test's call report when the call failed as its known defect or passed.
_KNOWN_DEFECT_PROPERTY = "known_defect"
# Set on a report of any phase ended by the simulator being unavailable, with the status.
_SIMULATOR_UNAVAILABLE_PROPERTY = "simulator_unavailable"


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
    unavailable_status = _simulator_unavailable_status(call.excinfo)
    bug_id = item.stash.get(_BUG_ID_STASH_KEY, None) if call.when == "call" else None
    known_defect_failure = None if bug_id is None else _known_defect_failure(call.excinfo, bug_id)
    if known_defect_failure is not None:
        call.excinfo = known_defect_failure
    report = yield
    if bug_id is not None and (known_defect_failure is not None or report.passed):
        report.user_properties.append((_KNOWN_DEFECT_PROPERTY, bug_id))
    if unavailable_status is not None:
        report.user_properties.append((_SIMULATOR_UNAVAILABLE_PROPERTY, unavailable_status))
    return report


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_sessionfinish(session: pytest.Session) -> Generator[None, None, None]:
    yield
    terminal = session.config.pluginmanager.get_plugin("terminalreporter")
    if terminal is not None and not is_xdist_worker(session):
        terminal.write_line(
            _run_summary(
                failed_reports=[
                    *terminal.stats.get("failed", []),
                    *terminal.stats.get("error", []),
                ],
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


def _simulator_unavailable_status(
    excinfo: pytest.ExceptionInfo[BaseException] | None,
) -> int | None:
    """Return the status of the ApiError saying the simulator is unavailable, or None."""
    error = None if excinfo is None else excinfo.value
    if isinstance(error, ApiError) and error.is_simulator_unavailable:
        return error.status
    return None


def _run_summary(
    *,
    failed_reports: Collection[pytest.TestReport | pytest.CollectReport],
    passed_reports: Iterable[pytest.TestReport],
) -> str:
    """Return the run's one-line summary from its failed or errored and its passed reports."""
    # .github/workflows/ci.yml mirrors this line's clause labels, such as "Unexpected failures: ".
    failures = len(failed_reports)
    known_defects = _property_values(failed_reports, _KNOWN_DEFECT_PROPERTY)
    unavailable_statuses = _property_values(failed_reports, _SIMULATOR_UNAVAILABLE_PROPERTY)
    known_defects_clause = (
        f": known defects {', '.join(sorted(set(known_defects)))}" if known_defects else ""
    )
    unavailable_clause = (
        f"Simulator unavailable: {len(unavailable_statuses)} "
        f"(HTTP {', '.join(sorted(set(unavailable_statuses), key=int))}). "
        if unavailable_statuses
        else ""
    )
    unexpected_failures = failures - len(known_defects) - len(unavailable_statuses)
    summary = (
        f"{failures} failed{known_defects_clause}. "
        f"{unavailable_clause}Unexpected failures: {unexpected_failures}"
    )
    fixed_defects = sorted(
        set(_property_values(passed_reports, _KNOWN_DEFECT_PROPERTY)) - set(known_defects)
    )
    if fixed_defects:
        summary += f". Fixed defects: {', '.join(fixed_defects)} (remove the {_MARKER} marker)"
    return summary


def _property_values(
    reports: Iterable[pytest.TestReport | pytest.CollectReport], name: str
) -> list[str]:
    """Return the values of the user property `name` on the reports; a CollectReport has none."""
    return [
        str(value)
        for report in reports
        if isinstance(report, pytest.TestReport)
        for property_name, value in report.user_properties
        if property_name == name
    ]
