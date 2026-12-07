#!/usr/bin/env bash
# T1-4: Pi 5에서 ORB-SLAM3 빌드 (Claude 작성, 사용자 검토).
# 전제: Pangolin이 $BENCH/install에 설치됨, ORB_SLAM3가 $BENCH/ORB_SLAM3에 clone됨.
# 사용: bash build_orbslam3.sh   (Pi에서 실행)
set -euo pipefail

BENCH="${BENCH:-$HOME/dev_ws/vio_bench}"
JOBS="${JOBS:-3}"          # 4코어, 램 8GB. 메모리 부족을 피하려고 코어 수보다 적게 사용
SRC="$BENCH/ORB_SLAM3"
PANGOLIN_DIR="$BENCH/install/lib/cmake/Pangolin"

cd "$SRC"
for t in DBoW2 g2o Sophus; do
  echo "== Thirdparty/$t =="
  extra=()
  # Sophus는 -Werror로 빌드되는데, GCC 13 aarch64에서 테스트 코드(test_sim2)가
  # -Warray-bounds 오류를 낸다. 헤더 라이브러리이므로 테스트/예제는 빌드하지 않는다.
  [ "$t" = Sophus ] && extra=(-DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF)
  mkdir -p "Thirdparty/$t/build"
  (cd "Thirdparty/$t/build" && cmake .. -DCMAKE_BUILD_TYPE=Release "${extra[@]}" && make -j"$JOBS")
done

echo "== Vocabulary =="
[ -f Vocabulary/ORBvoc.txt ] || tar -xf Vocabulary/ORBvoc.txt.tar.gz -C Vocabulary

echo "== ORB_SLAM3 =="
# Pangolin 0.9.x 헤더가 C++14 (std::decay_t 등)를 요구하지만 ORB-SLAM3는 -std=c++11을 강제한다.
# 업스트림의 c++14_comp 브랜치와 같은 방향의 최소 패치. (멱등)
sed -i 's/-std=c++11/-std=c++14/' CMakeLists.txt

# 측정용 패치 (멱등): (1) 뷰어 끄기 - 화면 없는 SSH 실행, 뷰어 CPU 사용 제외
# (2) 프레임별 "index,timestamp,처리시간[s],추적상태"를 track_times.csv에 기록 (시간 측정 구간 밖)
EX=Examples/Monocular-Inertial/mono_inertial_euroc.cc
sed -i 's/ORB_SLAM3::System::IMU_MONOCULAR, true)/ORB_SLAM3::System::IMU_MONOCULAR, false)/' "$EX"
# 줄마다 flush(std::endl): 종료 단계에서 비정상 종료해도 기록이 남아야 한다. 이전 패치 줄은 지우고 다시 넣는다.
sed -i '/track_times.csv/d' "$EX"
sed -i '/vTimesTrack\[ni\]=ttrack;/a\            static std::ofstream ft("track_times.csv"); ft.precision(17); ft << ni << "," << tframe << "," << ttrack << "," << SLAM.GetTrackingState() << std::endl;' "$EX"
grep -q 'IMU_MONOCULAR, false)' "$EX" && grep -q 'track_times.csv' "$EX" || { echo "측정 패치 적용 실패" >&2; exit 1; }
mkdir -p build
cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DPangolin_DIR="$PANGOLIN_DIR"
make -j"$JOBS"
