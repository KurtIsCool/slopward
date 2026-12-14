"""Check only the original, local showcase functions; never run arbitrary input code."""
from mean_before import mean as before
from mean_after import mean as after


def main():
    assert before([2, 4, 6]) == after([2, 4, 6]) == 4.0
    try:
        before([])
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError('The before fixture is expected to raise on an empty list')
    assert after([]) is None
    assert before([0]) == after([0]) == 0.0
    assert before([-4, -2]) == after([-4, -2]) == -3.0
    print('Displayed nonempty/empty cases and two preservation controls passed.')


if __name__ == '__main__':
    main()
