# 吞食者 · 资产源码

1 Blender 单位代表 1,000 公里。世界原点是地心，北极和大环轴向均为 +Z。大环名义内、外半径为 15 和 25。

从仓库根目录运行 README 的命令。独立货舱入口为 `source/build_carrier.py`。完整场景由 `source/build.py` 调用 `finalize.py`、`director_scene.py`，镜头 04 的修订集中在 `freight_take.py`。用 `DEV_BLEND` 指定完整场景的另存路径。

修改随库贴图时同步维护 `manifests/textures.json` 和相应署名。运行 `python tools/prepare.py --check` 可离线检查输入。提交前按 [README](README.md) 重建受影响的场景。成片、生成的场景、渲染日志和中间帧留在本地。
