#!/usr/bin/env python3
"""T1-4: run_bench.py 결과 요약, 플롯, evo 입력 변환 (Claude 작성).

사용 (PC):  .venv-eval/bin/python tools/vio_bench/analyze.py <결과 폴더>
출력:       <결과 폴더>/summary.txt, plot.png, traj_tum.txt
궤적 오차:  .venv-eval/bin/evo_ape euroc <seq>/mav0/state_groundtruth_estimate0/data.csv \
            <결과 폴더>/traj_tum.txt -va --correct_scale
            (--correct_scale 없이도 한 번 실행해 단안+IMU의 스케일 오차를 확인한다)
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# ORB-SLAM3 Tracking::eTrackingState
STATES = {-1: "SYSTEM_NOT_READY", 0: "NO_IMAGES", 1: "NOT_INITIALIZED", 2: "OK",
          3: "RECENTLY_LOST", 4: "LOST", 5: "OK_KLT"}


def main(d):
    d = Path(d)
    rows = [r for r in csv.reader(open(d / "track_times.csv")) if len(r) == 4]
    ms = np.array([float(r[2]) for r in rows]) * 1000
    state = np.array([int(r[3]) for r in rows])
    t = np.array([float(r[1]) for r in rows])
    t = t - t[0]
    smp = list(csv.DictReader(open(d / "samples.csv")))
    col = lambda k: np.array([float(r[k]) for r in smp])

    lines = [(d / "meta.txt").read_text().strip(), ""]

    def stats(label, x):
        if len(x) == 0:
            lines.append(f"{label}: 해당 프레임 없음")
            return
        p95 = np.percentile(x, 95)
        lines.append(f"{label} (n={len(x)}): mean {x.mean():.1f} ms, median {np.median(x):.1f}, "
                     f"p95 {p95:.1f}, max {x.max():.1f} -> 처리 가능 {1000 / x.mean():.1f} Hz(mean), "
                     f"{1000 / p95:.1f} Hz(p95)")

    stats("처리 시간 전체", ms)
    stats("처리 시간 추적 OK", ms[state == 2])
    lines.append("추적 상태: " + ", ".join(
        f"{STATES.get(int(s), s)}={int((state == s).sum())}" for s in np.unique(state)))
    ok = np.flatnonzero(state == 2)
    lines.append(f"첫 OK 프레임: {ok[0]} ({t[ok[0]]:.1f} s)" if len(ok) else "OK 상태 없음 (초기화 실패)")
    if smp:
        lines.append(f"프로세스 CPU (1코어=100%): mean {col('proc_cpu_pct').mean():.0f}%, "
                     f"max {col('proc_cpu_pct').max():.0f}%")
        lines.append(f"시스템 CPU: mean {col('sys_cpu_pct').mean():.0f}%, max {col('sys_cpu_pct').max():.0f}%")
        lines.append(f"RSS max {col('rss_mb').max():.0f} MB, 온도 max {col('temp_c').max():.1f} C, "
                     f"클럭 min/max {col('freq_mhz').min():.0f}/{col('freq_mhz').max():.0f} MHz")

    # 궤적: EuRoC 저장 형식(timestamp[ns] x y z qx qy qz qw) -> TUM(timestamp[s] ...)
    traj = sorted(d.glob("f_*.txt"))
    if traj:
        out = []
        for line in open(traj[0]):
            v = line.split()
            if len(v) == 8:
                out.append(" ".join([f"{float(v[0]) / 1e9:.9f}", *v[1:]]))
        (d / "traj_tum.txt").write_text("\n".join(out) + "\n")
        lines.append(f"궤적 pose 수: {len(out)} / 입력 프레임 {len(rows)}")
    else:
        lines.append("궤적 파일 없음")

    text = "\n".join(lines) + "\n"
    (d / "summary.txt").write_text(text)
    print(text, end="")

    fig, ax = plt.subplots(3, 1, figsize=(10, 9))
    ax[0].plot(t, ms, lw=0.6)
    ax[0].axhline(100, color="red", ls="--", lw=1, label="100 ms (10 Hz)")
    ax[0].set(ylabel="track time [ms]", xlabel="dataset time [s]")
    ax[0].legend()
    ax[1].step(t, state, where="post")
    ax[1].set(ylabel="tracking state", xlabel="dataset time [s]")
    ax[1].set_yticks(sorted(STATES), [STATES[k] for k in sorted(STATES)], fontsize=7)
    if smp:
        ax[2].plot(col("t_s"), col("sys_cpu_pct"), label="system CPU %")
        ax[2].plot(col("t_s"), col("temp_c"), label="temp C")
        ax[2].set(xlabel="wall time [s] (includes vocabulary load)")
        ax[2].legend()
    fig.tight_layout()
    fig.savefig(d / "plot.png", dpi=120)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
