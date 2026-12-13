import YumeLib.YumeBase as base


def nested_list(depth):
    if not base.type_check(depth, int, True):
        raise TypeError("depth must be a integer.")
    if depth < 1:
        raise ValueError("depth must be greater than 0.")
    if depth == 1:
        return []
    return [nested_list(depth - 1)]
