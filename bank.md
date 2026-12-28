# 题库格式

使用 UTF-8 JSON。专项练习按顺序切组，最后一组保留余题。示例展示四种题目写法。

```json
{
  "title":"统计学 · 概念练习",
  "mode":"drill",
  "groupSize":4,
  "questions":[
    {"q":"2、4、9 的中位数是多少？","options":["2","4","5","9"],"key":"B","cn":"从小到大排列后，居中的数为 4。","en":"The middle ordered value is 4."},
    {"q":"下列哪些量一定非负？","options":["方差","均值","标准差","协方差"],"key":"AC","cn":"方差由平方偏差求得，标准差为它的非负平方根。均值和协方差都可能为负。","en":"Variance is based on squared deviations and its square root is nonnegative. Means and covariances can be negative."},
    {"q":"互斥的两个事件必然独立。","key":"F","cn":"当两事件的概率均为正时，交集概率为零，概率乘积却大于零。","en":"For disjoint events of positive probability, the intersection has zero probability while the product is positive."},
    {"q":"解释总体参数与样本统计量的区别。","cn":"总体参数描述整个总体，例如总体均值。样本统计量从样本计算得到，例如样本均值，通常随抽样而变化。","en":"A parameter describes a population. A statistic is computed from a sample and may vary from sample to sample.","rubric":["总体参数描述整个总体","样本统计量由样本计算，通常随抽样变化"]}
  ]
}
```

整卷或具名分组改用以下结构。每个 sets 元素为一卷或一组，sections 为卷内各大题，可自由增加。不要同时使用顶层 questions 和 sets。

```json
{
  "title":"数学模拟测试",
  "mode":"exam",
  "sets":[{"name":"A 卷","sections":[
    {"name":"判断","questions":[{"q":"0 是偶数。","key":"T","points":2,"cn":"0 等于 2 乘以整数 0。","en":"Zero is twice the integer zero."}]},
    {"name":"计算","choose":1,"questions":[
      {"q":"计算表中数值的加权均值。","table":{"header":["数值","权重"],"rows":[[2,1],[8,2]]},"en":"The weighted mean is (2 + 16) / 3 = 6.","cn":"加权和为 18，除以权重和 3 得 6。","rubric":["加权和为 18","除以 3 得 6"]},
      {"q":"解方程 2x + 3 = 9。","en":"Subtracting 3 gives 2x = 6. Dividing by 2 gives x = 3.","cn":"移项得 2x = 6，两边除以 2 得 x = 3。","rubric":["移项得 2x = 6","解得 x = 3"]}
    ]}
  ]}]
}
```

- 仅用示例字段。题干 q 必填。cn 和 en 至少一种，默认两种。可附 source 字符串，仅提交后显示。table 可附 title，列数一致。公式用清晰的纯文本、上下标和换行，内容按文本显示。
- key 为单选字母或多选连续字母串，如 ACD，options 放 2 至 12 个无字母前缀的选项。多选完全匹配得分。判断题仅给 T 或 F，不填 options。客观题默认 1 分，可用 points 指定正整数分值。
- 名词解释、填空、简答、证明、论述等用 rubric 字符串数组，不填 key 或 options。数组长度即原始分值，如另写 points 必须相等。多小问在题干、两种答案与得分点中按相同序号对应。
- choose 省略时全答，选答时同一大题各题等分。total 省略时按应答原始分计，明确需折算时填写该大题目标总分。不同分值可拆分成不同大题。
- 构建脚本使用 Python 3 标准库，运行时可从任意目录传入绝对路径。仅在已确认重建本次输出时加 --force。脚本校验格式和分数，内容正确性需另行核查。
