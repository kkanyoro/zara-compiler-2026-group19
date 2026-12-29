"""SLR(1) parse-table construction."""

EPSILON = ""
END = "EOF"


def build_table(productions: list[tuple[str, tuple[str, ...]]]):
    """productions[0] must be the augmented start rule.

    Returns (action, goto), each keyed by (state, symbol).
    """
    heads = {head for head, _ in productions}
    first: dict[str, set[str]] = {head: set() for head in heads}
    follow: dict[str, set[str]] = {head: set() for head in heads}
    follow[productions[0][0]].add(END)

    def first_of(symbols) -> set[str]:
        result: set[str] = set()
        for symbol in symbols:
            options = first[symbol] if symbol in heads else {symbol}
            result |= options - {EPSILON}
            if EPSILON not in options:
                return result
        return result | {EPSILON}

    changed = True
    while changed:
        changed = False
        for head, body in productions:
            updates = [(first[head], first_of(body))]
            for i, symbol in enumerate(body):
                if symbol in heads:
                    rest = first_of(body[i + 1:])
                    extra = follow[head] if EPSILON in rest else set()
                    updates.append((follow[symbol], (rest - {EPSILON}) | extra))
            for target, new in updates:
                if not new <= target:
                    target |= new
                    changed = True

    def closure(items):
        result, pending = set(items), list(items)
        while pending:
            rule, dot = pending.pop()
            body = productions[rule][1]
            if dot < len(body) and body[dot] in heads:
                for i, (head, _) in enumerate(productions):
                    if head == body[dot] and (i, 0) not in result:
                        result.add((i, 0))
                        pending.append((i, 0))
        return frozenset(result)

    states = [closure({(0, 0)})]
    index = {states[0]: 0}
    action: dict[tuple[int, str], tuple[str, int]] = {}
    goto: dict[tuple[int, str], int] = {}

    def put(key, value):
        if action.setdefault(key, value) != value:
            raise ValueError(f"Conflict at {key}: {action[key]} vs {value}")

    for number, state in enumerate(states):  # the list grows as we go
        moves: dict[str, set] = {}
        for rule, dot in sorted(state):
            head, body = productions[rule]
            if dot < len(body):
                moves.setdefault(body[dot], set()).add((rule, dot + 1))
            elif rule == 0:
                put((number, END), ("accept", 0))
            else:
                for terminal in sorted(follow[head]):
                    put((number, terminal), ("reduce", rule))
        for symbol, items in moves.items():
            target = closure(items)
            if target not in index:
                index[target] = len(states)
                states.append(target)
            if symbol in heads:
                goto[number, symbol] = index[target]
            else:
                put((number, symbol), ("shift", index[target]))

    return action, goto