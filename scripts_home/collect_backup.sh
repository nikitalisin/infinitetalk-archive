#!/bin/bash
# Собирает всё локальное важное в один каталог для заливки на GitHub.
set -u

H=/home/nikitalisin
W=/mnt/c/Users/NikitaLisin
OUT=$H/infinitetalk-archive
CN=$H/comfyui/ComfyUI/custom_nodes
KM=$H/Downloads/keyframe_mask

rm -rf "$OUT"
mkdir -p "$OUT"/{notes,notes/memory,pipeline,workflows,custom_nodes,patches,scripts_home,media/sources,media/results,env,windows}

say() { echo ">>> $*"; }

# ---------- 1. keyframe_mask: только код ----------
say "pipeline (keyframe_mask code)"
find "$KM" -maxdepth 1 -type f \( -name '*.py' -o -name '*.sh' -o -name '*.html' -o -name '*.md' \) \
  -exec cp {} "$OUT/pipeline/" \;
cp "$KM/rh_config.json" "$OUT/pipeline/" 2>/dev/null

# ---------- 2. воркфлоу ----------
say "workflows"
find "$KM" -maxdepth 1 -type f -name 'WF_*.json' -exec cp {} "$OUT/workflows/" \;
cp "$KM/RH_wf.json" "$KM/TEST_bodybox.json" "$OUT/workflows/" 2>/dev/null
cp "$H/Downloads/GOLDEN_movingmask_1-2speakers_19jun.json" "$OUT/workflows/" 2>/dev/null
# золотой файл мог лежать в другом месте
find "$H" -maxdepth 2 -name 'GOLDEN*.json' -exec cp {} "$OUT/workflows/" \; 2>/dev/null

# ---------- 3. кастом-ноды без гита (КРИТИЧНО) ----------
say "custom_nodes"
cp -r "$CN/comfyui-sam3" "$OUT/custom_nodes/comfyui-sam3-PATCHED"
rm -rf "$OUT/custom_nodes/comfyui-sam3-PATCHED/__pycache__" \
       "$OUT/custom_nodes/comfyui-sam3-PATCHED/assets"
find "$OUT/custom_nodes/comfyui-sam3-PATCHED" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null

cp -r "$CN/multitalk_target_selector" "$OUT/custom_nodes/multitalk_target_selector"
rm -rf "$OUT/custom_nodes/multitalk_target_selector/__pycache__"

cp -r "$CN/ComfyUI-WanAudioTokenGate" "$OUT/custom_nodes/ComfyUI-WanAudioTokenGate"
rm -rf "$OUT/custom_nodes/ComfyUI-WanAudioTokenGate/.git"
find "$OUT/custom_nodes/ComfyUI-WanAudioTokenGate" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null

# ---------- 4. патчи WanVideoWrapper ----------
say "patches (WanVideoWrapper)"
WVW="$CN/ComfyUI-WanVideoWrapper"
P="$OUT/patches/wanvideowrapper"
mkdir -p "$P/backups"

# 4a. незакоммиченный патч drop_frames
git -C "$WVW" diff > "$P/01_UNCOMMITTED_drop_frames.patch" 2>&1

# 4b. коммит ветки prev-latent (нигде не запушен)
git -C "$WVW" log --oneline -5 > "$P/branch_prev-latent_log.txt" 2>&1
git -C "$WVW" format-patch -1 HEAD --stdout > "$P/02_COMMIT_prev-latent.patch" 2>&1
git -C "$WVW" rev-parse HEAD > "$P/HEAD_sha.txt" 2>&1
git -C "$WVW" describe --all --always HEAD~1 > "$P/base_ref.txt" 2>&1

# 4c. живые файлы целиком (чтобы не зависеть от применимости патча)
mkdir -p "$P/live_files/multitalk" "$P/live_files/wanvideo_modules"
cp "$WVW/multitalk/multitalk_loop.py" "$P/live_files/multitalk/" 2>/dev/null
cp "$WVW/multitalk/nodes.py"          "$P/live_files/multitalk/" 2>/dev/null
cp "$WVW/wanvideo/modules/model.py"   "$P/live_files/wanvideo_modules/" 2>/dev/null
cp "$WVW/nodes_sampler.py"            "$P/live_files/" 2>/dev/null

# 4d. бэкапы-точки отката
cp "$WVW"/multitalk/*.bak_* "$P/backups/" 2>/dev/null
cp "$WVW"/wanvideo/modules/*.bak_* "$P/backups/" 2>/dev/null
cp -r "$WVW/_perwindow_mask_backup" "$P/backups/" 2>/dev/null

# 4e. старые готовые диффы
cp "$H/Downloads/wanvideowrapper_perwindow.patch" "$P/" 2>/dev/null
cp "$KM/wanwrapper_patches.diff" "$P/" 2>/dev/null

# ---------- 5. скрипты из ~ ----------
say "scripts_home"
find "$H" -maxdepth 1 -type f \( -name '*.py' -o -name '*.sh' -o -name '*.ipynb' \) \
  -exec cp {} "$OUT/scripts_home/" \;
cp "$H/ab_prompt.json" "$OUT/scripts_home/" 2>/dev/null

# ---------- 6. заметки ----------
say "notes"
cp "$H/Downloads/letter_to_kijai.md"        "$OUT/notes/" 2>/dev/null
cp "$H/Downloads/kj_issue_body.md"          "$OUT/notes/" 2>/dev/null
cp "$H/Downloads/infinite_talk_session_log.md" "$OUT/notes/" 2>/dev/null
cp "$H/Downloads/infinitetalk_auto_masks_INSTRUCTIONS.md" "$OUT/notes/" 2>/dev/null
cp "$H/Downloads/infinitetalk_auto_masks.py" "$OUT/pipeline/" 2>/dev/null
cp "$KM/README_СВОДКА.md"                   "$OUT/notes/" 2>/dev/null
cp "$H/Downloads/_README_КАКОЙ_ФАЙЛ_РАБОЧИЙ.txt" "$OUT/notes/" 2>/dev/null
cp "$H/Downloads/cell10_fix.txt"            "$OUT/notes/" 2>/dev/null

# память Claude
cp "$W"/.claude/projects/--wsl-localhost-Ubuntu-22-04-home-nikitalisin/memory/*.md \
   "$OUT/notes/memory/" 2>/dev/null

# ---------- 7. медиа ----------
say "media"
for f in black_src.mp4 202134_src.mp4 demo.mp4 curly_from60.mp4 black_snd.mp3; do
  cp "$KM/$f" "$OUT/media/sources/" 2>/dev/null
done
cp "$H"/Downloads/*.mp4 "$OUT/media/results/" 2>/dev/null
cp "$KM"/_composite/*.mp4 "$OUT/media/results/" 2>/dev/null

# ---------- 8. окружение ----------
say "env"
cp "$H/.bashrc" "$OUT/env/bashrc" 2>/dev/null
cp "$H/.gitconfig" "$OUT/env/gitconfig" 2>/dev/null
cp "$H/.bash_history" "$OUT/env/bash_history.txt" 2>/dev/null
cp "$H/.it_drop_frames" "$OUT/env/it_drop_frames.txt" 2>/dev/null
"$H/kf_venv/bin/pip" freeze > "$OUT/env/kf_venv_requirements.txt" 2>&1
ls -1 "$CN" > "$OUT/env/comfyui_custom_nodes_list.txt" 2>&1
ls -1 "$H/comfyui/ComfyUI/models"/* > "$OUT/env/comfyui_models_tree.txt" 2>&1
git -C "$H/comfyui/ComfyUI" log --oneline -1 > "$OUT/env/comfyui_core_commit.txt" 2>&1
nvidia-smi > "$OUT/env/gpu.txt" 2>&1

# diffusion-pipe конфиги
mkdir -p "$OUT/env/diffusion-pipe"
cp "$H/diffusion-pipe/examples"/*.toml "$OUT/env/diffusion-pipe/" 2>/dev/null
git -C "$H/diffusion-pipe" diff > "$OUT/env/diffusion-pipe/local_changes.diff" 2>&1

# ---------- 9. Windows-сторона ----------
say "windows"
mkdir -p "$OUT/windows/desktop" "$OUT/windows/infinite_talk" "$OUT/windows/ff_matrix"
cp "$W/Desktop/Runs.txt"      "$OUT/windows/desktop/" 2>/dev/null
cp "$W/Desktop/wan.txt"       "$OUT/windows/desktop/" 2>/dev/null
cp "$W/Desktop/prompt.txt"    "$OUT/windows/desktop/" 2>/dev/null
cp "$W/Desktop/Hash Hexdge.txt" "$OUT/windows/desktop/" 2>/dev/null
cp "$W/Desktop/report about gen fox.txt" "$OUT/windows/desktop/" 2>/dev/null
cp "$W/Desktop/WF_COMBO.json" "$OUT/workflows/" 2>/dev/null
cp "$W/Desktop"/TEST_combo_*.mp4 "$OUT/media/results/" 2>/dev/null

cp "$W/Documents/Infinite talk"/*.json "$OUT/workflows/" 2>/dev/null
cp "$W/Documents/Infinite talk"/*.md   "$OUT/notes/" 2>/dev/null
cp "$W/Documents/Infinite talk"/*.mp4  "$OUT/windows/infinite_talk/" 2>/dev/null
cp "$W/Documents/Infinite talk"/получилось/* "$OUT/windows/infinite_talk/" 2>/dev/null

cp "$W/Documents"/*.ps1 "$OUT/windows/ff_matrix/" 2>/dev/null
cp "$W/Documents/FF_configs.md" "$OUT/windows/ff_matrix/" 2>/dev/null
cp "$W/Documents/cell10_full.txt" "$OUT/notes/" 2>/dev/null
cp "$W/Downloads"/Infinitetalk_*.json "$OUT/workflows/" 2>/dev/null

echo ""
echo "=========== ИТОГ ==========="
du -sh "$OUT"
echo "--- по разделам ---"
du -sh "$OUT"/*/ | sort -rh
echo "--- файлов ---"
find "$OUT" -type f | wc -l
echo "--- крупнее 40MB (лимит GitHub 100MB) ---"
find "$OUT" -type f -size +40M -printf '%s %p\n'
