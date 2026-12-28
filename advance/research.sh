#!/bin/bash
# Single entry point for the 60 mm study. All paths relative to advance/.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/scripts" MPLBACKEND=Agg
export MPLCONFIGDIR="/tmp/nbv60-mpl-$UID"
mkdir -p "$MPLCONFIGDIR"
py=/usr/bin/python3
mode=help
if [ "$#" -gt 0 ]; then mode="$1"; shift; fi
case "$mode" in
    swing)
        "$py" -u swing/launch.py "$@"
        ;;
    cert-arcs)
        "$py" -u audit/accurate/verify.py "$@"
        ;;
    silhouette)
        "$py" -u sil/launch.py "$@"
        ;;
    relay)
        "$py" -u relay/start.py "$@"
        ;;
    film)
        if [ "${1:-}" = check ]; then
            "$py" -u screen/review.py
        else
            "$py" -u screen/produce.py "$@"
        fi
        ;;
    external)
        "$py" -u scripts/xfr.py "$@"
        ;;
    studio)
        "$py" -u studio/app.py "$@"
        ;;
    lab)
        "$py" -u scripts/lab.py "$@"
        ;;
    rederive)
        "$py" -u audit/rederive.py "$@"
        ;;
    repeat)
        "$py" -u scripts/repeat_run.py "$@"
        ;;
    progress)
        "$py" -u scripts/progress.py "$@"
        ;;
    gallery)
        "$py" -u scripts/casebook.py complete
        ;;
    blind)
        "$py" -u hull/blind_replay.py "$@"
        ;;
    test)
        sha256sum --quiet -c manifests/final-inputs.lock
        bin/test_core
        bin/test_cloud
        "$py" -u scripts/sanity.py R1 R2 R3 R4 TBSc P0F P3F
        chamber/test
        ;;
    demo|reproduce|replicate-all)
        mkdir -p review
        job=small
        if [ "$mode" = reproduce ]; then job=core; fi
        if [ "$mode" = replicate-all ]; then job=all; fi
        # Allocate a new result directory by default. Supplying --out resumes the same run.
        output=()
        if [[ " $* " != *" --out "* && " $* " != *" --out="* ]]; then
            d=$(mktemp -d "review/$job.XXXXXXXX")
            echo "Output directory $d"
            output=(--out "$d")
        fi
        if [ "$job" != small ] || [ ! -x review/build/sim ] || [ ! -x review/build/generate ]; then
            audit/rebuild.sh
        fi
        "$py" -u audit/reproduce.py "$job" "$@" "${output[@]}"
        ;;
    tables)
        "$py" -u audit/reproduce.py check "$@"
        ;;
    curve-demo|curve-reproduce|curve-tables)
        if [ "$mode" = curve-reproduce ] || [ ! -x review/curve_build/sim ] || [ ! -x review/curve_build/generator ] || [ ! -x review/curve_build/transfer ]; then
            audit/rebuild_curve.sh
        fi
        if [ "$mode" = curve-demo ]; then
            "$py" -u audit/recheck_curve.py curve_look_dev --tiny "$@"
        else
            flags=()
            if [ "$mode" = curve-tables ]; then flags=(--check); fi
            for key in curve_test curve_transfer; do
                "$py" -u audit/recheck_curve.py "$key" "$@" "${flags[@]}"
            done
            "$py" -u audit/transfer_pairs.py "$@"
        fi
        ;;
    resume)
        /bin/bash scripts/resume.sh "$@"
        ;;
    extra)
        "$py" -u scripts/diagnostics.py "$@"
        ;;
    pose)
        "$py" -u audit/pose_replay.py "$@"
        ;;
    arc-pose)
        "$py" -u audit/arc_pose.py "$@"
        ;;
    light)
        if ! command -v node >/dev/null; then
            echo '本机未在 PATH 中找到 Node，可在浏览器打开 viewer/choices.html 独立复算所选状态。' >&2
            exit 127
        fi
        node audit/window_light.js "$@"
        ;;
    switch)
        "$py" -u audit/intervene.py replay "$@"
        ;;
    branch)
        "$py" -u scripts/fork_view.py "$@"
        ;;
    trace)
        "$py" -u scripts/casebook.py one "$@"
        ;;
    scan|audit|verify|deep)
        "$py" -u scripts/release_check.py "$mode" "$@"
        ;;
    figures)
        "$py" -u publication/draw.py "$@"
        ;;
    paper)
        "$py" -u publication/publish.py "$@"
        ;;
    help|--help|-h)
        cat <<'EOF'
./research.sh test                                   几何、传感、约束及隐藏物干预
./research.sh swing check                            核对七类入口转向试验的归档、分区和断点
./research.sh swing all 4                            续算 SWP01、双门迁移和孤立细柱
./research.sh cert-arcs curve_fov                    用有界搜索重新定位连续圆弧接触点
./research.sh silhouette check                       核对近端轮廓双视点试验的归档、分区和断点
./research.sh silhouette all 4                       续算 SIL01 开发、验证、长缝和两组外推
./research.sh relay check                            核对无入口预告的交接条件与配置
./research.sh relay all 4                            续算 RLY01 验证、混合检验、直管与细柱
./research.sh lab --help                             自选本体、障碍数、净宽或导入新几何
./research.sh lab --model both --counts 2 5 --widths 70 86
./research.sh scan                                   只读核对已完成分区及配对统计
./research.sh audit [confirm ...]                    逐例核对原始轨迹与统计行，保留断点
./research.sh repeat --list                          列出可单独复算的批次
./research.sh repeat curve_test --methods R2 TBSc    归档程序与几何重算，每族首个母场景
./research.sh repeat curve_test --all --methods R2   复算全部该法场景并核对总表
./research.sh rederive [--fresh]                      用逐回合表重算主要比较与精确换号概率
./research.sh studio [--offscreen-test]               本机三维试验台，可编辑几何、运行与逐帧复核
./research.sh progress [--open] [--hash]              标准闭环批跑进度和末片摘要
./research.sh progress --review [--hash]              独立复算进度和逐分片摘要
./research.sh gallery                                复算完整三维回放目录
./research.sh film                                   在 review/film 重建双方法影片
./research.sh film check                             复核双方法影片与源记录
./research.sh demo [-j 2]                            验证集 160 回合独立复算
./research.sh reproduce [-j 6] [--out review/redo]    源码重编、重建场景、89,600 回合及主表
./research.sh replicate-all [-j 6]                   两批全部 211,200 回合重建
./research.sh tables [--out review/replay]           校验独立复算与论文主表
./research.sh curve-demo [-j 2] [--out review/case]  连续体开发场景 48 回合复算
./research.sh curve-reproduce [-j 4]                 连续弧重编、盲测及迁移重建
./research.sh curve-tables                           校验连续弧复算及成组推断
./research.sh resume [confirm comparison ...]        主批断点续跑
./research.sh extra confirm                          补充诊断
./research.sh pose [fk_gain P0 noFK ARflex R2]        冻结地图反事实
./research.sh arc-pose [arc_fk P0 noFK ARflex R2]   连续弧同图比较，支持 --examples --all --resume
./research.sh light [--all]                         光线独立复核，默认仅首选，需 Node
./research.sh switch <key> <tick> <slot>              失效回合单次转向
./research.sh blind                                  从头复核 65 条同观测反例与 72 条反查试算
./research.sh branch duct_520071_12 10 111            独立生成可旋转的两条分支
./research.sh trace confirm test matrix_510000 0 R2  单个闭环全状态复算
./research.sh figures                                重绘统计图
./research.sh paper                                  论文与可编辑工作簿
./research.sh verify                                 清单、论文数据和主表自检
./research.sh deep                                   增加原始数据摘要校验
EOF
        ;;
    *) echo "Unknown command $mode" >&2; exit 2 ;;
esac

