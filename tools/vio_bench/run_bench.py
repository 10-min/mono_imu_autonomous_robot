#!/usr/bin/env python3
"""T1-4: Pi에서 ORB-SLAM3 단안+IMU를 EuRoC 시퀀스로 실행하며 자원 사용을 기록 (Claude 작성).

사용 (Pi):  python3 run_bench.py <시퀀스 폴더(mav0의 상위)> <타임스탬프 이름: MH01, V101 ...> <실행 이름>
결과:       ~/dev_ws/vio_bench/results/<실행 이름>/
  meta.txt         측정 조건 (governor, 커밋, 종료 코드 등)
  samples.csv      1초 간격 CPU, 메모리, 온도, 클럭
  track_times.csv  프레임별 처리 시간과 추적 상태 (빌드 패치가 기록)
  f_<이름>.txt     추정 궤적 (EuRoC 형식)
  run.log          프로그램 출력
표준 라이브러리만 사용한다.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(os.environ.get("BENCH", Path.home() / "dev_ws" / "vio_bench"))
ORB = BENCH / "ORB_SLAM3"


def read(path, default=""):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def system_ticks():
    v = [int(x) for x in read("/proc/stat").split("\n")[0].split()[1:9]]
    return sum(v), v[3] + v[4]  # total, idle+iowait


def proc_ticks(pid):
    s = read(f"/proc/{pid}/stat")
    if not s:
        return None
    f = s.rsplit(")", 1)[1].split()
    return int(f[11]) + int(f[12])  # utime + stime


def status_kb(pid, key):
    for line in read(f"/proc/{pid}/status").splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1])
    return 0


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    seq = Path(sys.argv[1]).resolve()
    name = sys.argv[3]
    times = ORB / f"Examples/Monocular-Inertial/EuRoC_TimeStamps/{sys.argv[2]}.txt"
    cmd = [
        str(ORB / "Examples/Monocular-Inertial/mono_inertial_euroc"),
        str(ORB / "Vocabulary/ORBvoc.txt"),
        str(ORB / "Examples/Monocular-Inertial/EuRoC.yaml"),
        str(seq),
        str(times),
        name,
    ]
    for p in cmd[:5]:
        if not Path(p).exists():
            sys.exit(f"없는 경로: {p}")
    out = BENCH / "results" / name
    out.mkdir(parents=True, exist_ok=False)  # 기존 결과를 덮어쓰지 않음

    governor = read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor", "unknown")
    commit = subprocess.run(["git", "-C", str(ORB), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    ncpu = os.cpu_count()
    start = time.monotonic()
    with open(out / "run.log", "w") as log, open(out / "samples.csv", "w") as smp:
        smp.write("t_s,sys_cpu_pct,proc_cpu_pct,rss_mb,temp_c,freq_mhz\n")
        # Pangolin은 $BENCH/install에 설치돼 있어 로더 경로를 지정해야 한다
        libs = [str(BENCH / "install/lib"), os.environ.get("LD_LIBRARY_PATH", "")]
        env = dict(os.environ, LD_LIBRARY_PATH=":".join(x for x in libs if x))
        p = subprocess.Popen(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT)
        prev_sys, prev_proc, prev_t = system_ticks(), proc_ticks(p.pid) or 0, start
        peak_kb = 0
        hz = os.sysconf("SC_CLK_TCK")
        while p.poll() is None:
            time.sleep(1.0)
            now = time.monotonic()
            cur_sys, cur_proc = system_ticks(), proc_ticks(p.pid)
            if cur_proc is None or p.poll() is not None:
                break
            dt_total = cur_sys[0] - prev_sys[0]
            sys_pct = 100.0 * (1 - (cur_sys[1] - prev_sys[1]) / dt_total) if dt_total else 0.0
            # proc_cpu_pct: 한 코어 = 100%
            proc_pct = 100.0 * (cur_proc - prev_proc) / hz / (now - prev_t)
            peak_kb = max(peak_kb, status_kb(p.pid, "VmHWM"))
            temp = int(read("/sys/class/thermal/thermal_zone0/temp", "0")) / 1000
            freq = int(read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", "0")) / 1000
            smp.write(f"{now - start:.1f},{sys_pct:.1f},{proc_pct:.1f},"
                      f"{status_kb(p.pid, 'VmRSS') / 1024:.1f},{temp:.1f},{freq:.0f}\n")
            smp.flush()
            prev_sys, prev_proc, prev_t = cur_sys, cur_proc, now
    rc = p.wait()
    meta = (f"name={name}\ndate={time.strftime('%F %T')}\ngovernor={governor}\n"
            f"orb_slam3_commit={commit}\nncpu={ncpu}\nsequence={seq.name}\n"
            f"exit_code={rc}\nwall_s={time.monotonic() - start:.1f}\n"
            f"peak_rss_mb={peak_kb / 1024:.1f}\n")
    (out / "meta.txt").write_text(meta)
    print(meta + f"결과: {out}")
    sys.exit(0 if rc == 0 else 1)


if __name__ == "__main__":
    main()
