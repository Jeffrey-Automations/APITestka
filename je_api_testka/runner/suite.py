"""
Pick, order and run the actions of one action file: what ``apitestka run`` does with its options.

Tags choose the actions, plus whatever those depend on. ``depends_on`` orders them. With more than one
worker, neighbouring requests run at the same time, except that

* a request waits for the requests it ``depends_on`` and for those whose ``extract`` sets a variable it uses;
* any other command (loading a profile, starting a mock, writing a report) runs alone, in its place.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Mapping, Set, Tuple

from je_api_testka.data.template_render import placeholder_roots
from je_api_testka.runner.dependency_runner import action_dependencies, action_id, order_actions
from je_api_testka.runner.metadata import action_kwargs
from je_api_testka.runner.parallel_runner import run_actions_parallel
from je_api_testka.runner.tag_filter import filter_actions_by_tag

_EXTRACT: str = "extract"


@dataclass(frozen=True)
class SuiteOptions:
    """Which actions to run and how many requests may be in flight at once."""

    tags: Tuple[str, ...] = ()
    include_untagged: bool = False
    workers: int = 1


def select_actions(actions: List[list], tags: Iterable[str], include_untagged: bool = False) -> List[list]:
    """Return the actions with one of ``tags``, and the ones they depend on, in their original order."""
    chosen = {id(action) for action in filter_actions_by_tag(actions, tags, include_untagged)}
    by_id = {action_id(action): action for action in actions if action_id(action)}
    pending = [action for action in actions if id(action) in chosen]
    while pending:
        for name in action_dependencies(pending.pop()):
            dependency = by_id.get(name)
            if dependency is not None and id(dependency) not in chosen:
                chosen.add(id(dependency))
                pending.append(dependency)
    return [action for action in actions if id(action) in chosen]


def _extracted_names(action: list) -> Set[str]:
    extract = (action_kwargs(action) or {}).get(_EXTRACT)
    return set(extract) if isinstance(extract, Mapping) else set()


def parallel_batches(actions: List[list], is_request: Callable[[Any], bool]) -> List[List[list]]:
    """
    Split ordered ``actions`` into batches that run one after the other; a batch may run in parallel.

    :param is_request: tells from a command name whether the command may share a batch.
    """
    batches: Dict[int, List[list]] = {}
    level_of_id: Dict[str, int] = {}
    level_of_variable: Dict[str, int] = {}
    first, last = 0, -1
    for action in actions:
        if is_request(action[0]):
            needed = [level_of_id.get(name, -1) for name in action_dependencies(action)]
            needed += [level_of_variable.get(name, -1) for name in placeholder_roots(action[1:])]
            level = max([first, *(level + 1 for level in needed)])
        else:
            level = last + 1
            first = level + 1
        last = max(last, level)
        batches.setdefault(level, []).append(action)
        level_of_id[action_id(action)] = level
        level_of_variable.update(dict.fromkeys(_extracted_names(action), level))
    return [batches[level] for level in sorted(batches)]


def run_suite(actions: List[list], options: SuiteOptions, run: Callable[[list], Any],
              is_request: Callable[[Any], bool]) -> int:
    """Run the actions ``options`` select through ``run`` and return how many that were."""
    selected = order_actions(select_actions(actions, options.tags, options.include_untagged))
    if not selected:
        return 0
    if options.workers <= 1:
        run(selected)
        return len(selected)
    for batch in parallel_batches(selected, is_request):
        if len(batch) == 1:
            run(batch)
        else:
            run_actions_parallel(batch, max_workers=options.workers, runner=run)
    return len(selected)
