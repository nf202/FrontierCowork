# 022 便携独立数值参考

`portable_reference.py`仅使用Python标准库，可与题包一起交付，在任意目录运行：

```bash
python3 portable_reference.py \
  --task /path/to/CB-R2-022 \
  --output /path/to/reference.json
```

输入仅为题目下 `steps/stage-07/workdir/annual-sources/spend-*.csv` 的12份月报字段投影。不读取作者解、评分器、工作簿缓存、历史评测目录，不访问网络。输入路径与工作目录均可包含空格。

脚本用SQLite聚合精确整数便士，用Fraction计算固定9个月与3个月的月均及差值，输出第7、8、9阶段的Monthly、ServiceMonths、WindowBridge、Decisions与Management期望，以及12份输入的相对路径、SHA256、行数。按发布月统计，不把来源发布日期解释为法律或实际支付生效时间。

该参考用于独立数值复算；可编辑公式、原生软件状态、人改保留、权限、交接说明及CSV与工作簿自由备注一致性仍由相应检查验收。Decisions末列的null不要求合法自由备注必须为空。

便携验证共23项通过：复制脚本与仅含12份CSV的最小题目到仓库外，在隔离Python和无关工作目录运行，输出与原位置逐字节相同。三阶段4752个叶节点期望值与已审独立参考完全一致；缺失月份及重复来源行均被拒绝。详情见 `portable-reference-validation.json`；生成结果见 `portable-reference.json`。
