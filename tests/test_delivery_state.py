import pytest

from delivery.state import StateError, locked, read, transition, write


def test_persistent_resume_and_counters(tmp_path):
    path = tmp_path / 'state.json'
    state = {'schema_version': 1, 'status': 'implementing', 'next_action': 'repair S01',
             'budgets': {'schema_version': 1, 'max_slices_per_run': 6, 'max_repair_rounds_per_slice': 3, 'max_transient_retries_per_operation': 2}, 'run': {'id': 'initial', 'slices_completed': 0}, 'attempts': {'repair_rounds': {'S01': 2}, 'transient_retries': {'build': 1}}}
    with locked(path):
        write(path, transition(state, 'paused', 'resume S01', 'interrupted'))
    with locked(path):
        restored = read(path)
        restored.update(status='implementing', previous_status=None, blocker=None, next_action='repair S01')
        write(path, restored)
    assert read(path)['attempts'] == state['attempts']
    with pytest.raises(StateError):
        transition(restored, 'verified', 'done')


def test_lock_and_invalid_transitions(tmp_path):
    path = tmp_path / 'state.json'
    with locked(path):
        with pytest.raises(StateError, match='locked'):
            with locked(path):
                pass
    state = {'schema_version': 1, 'status': 'discovering', 'next_action': 'contract',
             'budgets': {'schema_version': 1, 'max_slices_per_run': 6, 'max_repair_rounds_per_slice': 3, 'max_transient_retries_per_operation': 2}, 'run': {'id': 'initial', 'slices_completed': 0}, 'attempts': {'repair_rounds': {}, 'transient_retries': {}}}
    with pytest.raises(StateError):
        transition(state, 'implementing', 'implement')
    with pytest.raises(StateError):
        transition(state, 'blocked', 'retry')
