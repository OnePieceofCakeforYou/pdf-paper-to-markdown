"""Exercise the public release checks with small synthetic papers."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class TranslationReleaseTests(unittest.TestCase):
    def verify(self, body, expected, *args, name="paper.zh-CN.md", audit_only=False):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / name
            path.write_text(body, encoding="utf-8")
            scripts = ("audit_markdown.py",) if audit_only else ("audit_markdown.py", "check_extraction_artifacts.py")
            for script in scripts:
                result = subprocess.run([sys.executable, "-B", str(HERE / script), str(path), *args],
                                        capture_output=True, encoding="utf-8")
                self.assertEqual(result.returncode, expected, (script, result.stdout, result.stderr))

    def test_source_block(self):
        sample = "<details><summary>英文原文 · PDF 第 3 页</summary>\n<p>some text</p>\n</details>"
        self.verify(sample, 1)
        self.verify(sample.replace("<", r"\<"), 1)
        self.verify(sample, 0, "--bilingual")

    def test_prose(self):
        self.verify("## 2 方法\n\nthe embedded condition c[19, 61]. At step t, it updates", 1)
        self.verify("## 参考文献\n\n[1] Smith. A study of the task.\n\n## 附录 A\n\nThe model uses the same parameters.", 1)
        self.verify("**表2。** 与《公约》第二条第2款有关的事项 典型的扩散流水线型机车。", 1)
        self.verify("**表 2。** 模型大小以亿计(B)。", 1)
        self.verify("5B 等于 5 亿个参数。", 1)
        self.verify("模型规模以亿计（B）。", 1, "--bilingual")
        self.verify("噪声 ⁇ N，处理序列长度见式（1）。", 1)
        self.verify("相取相取相取相取相取。", 1)
        self.verify("===== === +====;==== (====)====", 1)

    def test_omit_neurips_checklist(self):
        paper = "## 方法\n我们在正文中提及 NeurIPS Paper Checklist。\n\n## 附录 B\n补充实验。\n"
        self.verify(paper, 0)
        for title in ("NeurIPS Paper Checklist", "NeurIPS 论文检查清单",
                      "Appendix C. NeurIPS 2025 Paper Checklist"):
            with self.subTest(title=title):
                self.verify(paper + "\n## " + title + "\n", 1, audit_only=True)
        self.verify(paper + "\n## NeurIPS 论文检查清单\n", 0, "--include-neurips-checklist", audit_only=True)
        self.verify(paper + "\n## 实验检查清单\n记录测量环境。\n", 0)

    def test_valid_paper(self):
        self.verify("""# 中文论文
A Comparison of Methods for the Generation of Images
## 引言
扩散 Transformer（Diffusion Transformer，DiT）采用 [代码仓库](https://example.org) 的配置 [19, 61]。
**表 2。** 典型的扩散流水线。CogVideoX1.5-5B 简记为 Cog。参数量单位为十亿（B），5B 表示 50 亿个参数。
$$
x_{t-1}=f(x_t)
$$
## 参考文献
[1] A. Smith. The model uses the same parameters. 2025.
""", 0)
        self.verify("# English\n\nThe model uses the same parameters.\n\nTable 1. The results of the study.", 0, name="paper.en.md")
        self.verify("## 引言\n\n《公约》第二条规定了缔约方的义务。", 0)


if __name__ == "__main__":
    unittest.main()
