"""Plan shape key reordering while minimizing expensive Blender operator calls."""


def plan_moves(current, desired, allow_top=True):
    """Return (name, native_move_type, repetitions), preserving the first key.

    Keep the largest consecutive part of the target already in relative order,
    move its prefix to TOP and its suffix to BOTTOM. Prefer adjacent UP moves
    when those take fewer calls. Total calls never exceed the number of movable keys.
    """
    current = list(current)
    desired = list(desired)
    if (len(current) != len(desired) or len(set(current)) != len(current)
            or set(current) != set(desired)):
        raise ValueError('Shape key orders must contain the same unique names')
    if not current:
        return []
    if current[0] != desired[0]:
        raise ValueError('The Basis shape key must remain first')
    if current == desired:
        return []

    positions = {name: index for index, name in enumerate(current)}
    target = desired[1:]
    run_start = best_start = 0
    best_end = 1
    for index in range(1, len(target)):
        if positions[target[index]] < positions[target[index - 1]]:
            if not allow_top:
                break
            run_start = index
        if index + 1 - run_start > best_end - best_start:
            best_start, best_end = run_start, index + 1

    working = list(current)
    end_moves = []
    for name in reversed(target[:best_start]):
        index = working.index(name)
        if index != 1:
            end_moves.append((name, 'TOP', 1))
            working.insert(1, working.pop(index))
    for name in target[best_end:]:
        index = working.index(name)
        if index != len(working) - 1:
            end_moves.append((name, 'BOTTOM', 1))
            working.append(working.pop(index))

    # A one-row edit should stay a one-call edit rather than rebuilding the list.
    working = list(current)
    adjacent_moves = []
    adjacent_calls = 0
    for destination, name in enumerate(desired[1:], 1):
        index = working.index(name, destination)
        distance = index - destination
        adjacent_calls += distance
        if adjacent_calls > len(end_moves):
            return end_moves
        if distance:
            adjacent_moves.append((name, 'UP', distance))
            working.insert(destination, working.pop(index))
    return adjacent_moves
