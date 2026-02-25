from src.parsers.thread_dump_parser import parse_thread_dump


SAMPLE_DUMP = (
    '"http-nio-8080-exec-1" prio=5 os_prio=0 tid=0x00007f1234 BLOCKED\n'
    '\tat com.example.Service.process(Service.java:42)\n'
    '\t- waiting to lock <0x00000007abc> (a java.util.HashMap)\n'
    '"http-nio-8080-exec-2" prio=5 os_prio=0 tid=0x00007f1235 BLOCKED\n'
    '\tat com.example.Service.process(Service.java:42)\n'
    '\t- waiting to lock <0x00000007abc> (a java.util.HashMap)\n'
    '"http-nio-8080-exec-3" prio=5 os_prio=0 tid=0x00007f1236 RUNNABLE\n'
    '\tat com.example.Service.compute(Service.java:100)\n'
    '"http-nio-8080-exec-4" prio=5 os_prio=0 tid=0x00007f1237 WAITING\n'
    '\tat java.lang.Object.wait(Object.java)\n'
    '"http-nio-8080-exec-5" prio=5 os_prio=0 tid=0x00007f1238 TIMED_WAITING\n'
    '\tat java.lang.Thread.sleep(Thread.java)\n'
)


def test_thread_count():
    result = parse_thread_dump(SAMPLE_DUMP)
    assert result.total_threads == 5


def test_state_counts():
    result = parse_thread_dump(SAMPLE_DUMP)
    assert result.runnable == 1
    assert result.blocked == 2
    assert result.waiting == 1
    assert result.timed_waiting == 1


def test_deadlock_not_present():
    result = parse_thread_dump(SAMPLE_DUMP)
    assert result.deadlock_detected is False


def test_deadlock_detected():
    dump_with_deadlock = SAMPLE_DUMP + "\nFound one Java-level deadlock:\n"
    result = parse_thread_dump(dump_with_deadlock)
    assert result.deadlock_detected is True
    assert any("deadlock" in a.lower() for a in result.anomalies)


def test_empty_input():
    result = parse_thread_dump("")
    assert result.total_threads == 0
