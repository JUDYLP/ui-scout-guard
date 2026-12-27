import unittest
from ui_scout_guard import check


def button(name="保存", box=(0, 0, 80, 30), enabled=True):
    return {"name": name, "bbox": box, "enabled": enabled}


class AgreementTests(unittest.TestCase):
    def test_supported_requests(self):
        for q in ["保存", "点击保存", "点一下保存", "请保存", "请帮我点击保存", "帮我点一下保存"]:
            with self.subTest(q=q):
                self.assertTrue(check(q, [button()], 10, 10).matched)

    def test_prefix_is_not_a_substring_search(self):
        for q in ["不要保存", "别点保存", "是否保存", "请保存后退出", "保存设置", "保存或取消", "点保存"]:
            with self.subTest(q=q):
                self.assertFalse(check(q, [button()], 10, 10).matched)
        self.assertFalse(check("点击保存", [button("击保存")], 1, 1).matched)

    def test_literal_names_are_not_keywords(self):
        for label in ["识别", "区别", "不同意", "勿扰模式", "导出为 PDF"]:
            self.assertTrue(check("请点击" + label, [button(label)], 5, 5).matched)

    def test_untrusted_input(self):
        for q in [" 保存", "保存 ", "保\u200b存", "保\u3164存", "保\t存", "保存\n", None]:
            self.assertEqual(check(q, [button()], 1, 1).reason, "unsupported_request")

    def test_point_must_agree(self):
        nodes = [button(), button("取消", (80, 0, 160, 30))]
        self.assertTrue(check("保存", nodes, 0, 0).matched)
        self.assertTrue(check("保存", nodes, 79, 29).matched)
        self.assertFalse(check("保存", nodes, 80, 0).matched)
        self.assertTrue(check("取消", nodes, 80, 0).matched)
        self.assertFalse(check("保存", nodes, 0, 30).matched)

    def test_duplicate_and_prefix_ambiguity(self):
        for other in ["保存", "点击保存"]:
            nodes = [button(), button(other, (80, 0, 160, 30))]
            self.assertEqual(check("点击保存", nodes, 2, 2).reason, "ambiguous")

    def test_nested_boxes(self):
        nodes = [button(), button("容器", (0, 0, 100, 100))]
        self.assertEqual(check("保存", nodes, 10, 10).reason, "point_conflict")

    def test_disabled(self):
        self.assertFalse(check("保存", [button(enabled=False)], 10, 10).matched)
        nodes = [button(), button(box=(80, 0, 160, 30), enabled=False)]
        self.assertTrue(check("保存", nodes, 10, 10).matched)

    def test_malformed(self):
        for bad in [None, {}, button(enabled=1), button(box=(2, 0, 1, 9)),
                    button(box=(True, 0, 80, 30)), button("保\u200b存")]:
            self.assertEqual(check("保存", [button(), bad], 1, 1).reason, "invalid_snapshot")

    def test_ribbon(self):
        for text in ["文件\n菜单", "保\n存", "自动保存\n选项", "\u202aSheet1\u202c  -  Demo"]:
            other = button(text, (90, 0, 130, 40))
            self.assertTrue(check("我想点击自动保存", [button("自动保存"), other], 5, 5).matched)
            self.assertFalse(check(text, [other], 100, 5).matched)

    def test_display_conflicts(self):
        for text in ["保\n存", "保 存", "\u202a保存\u202c", "点\n击保存", "保\u200b存"]:
            other = button(text, (90, 0, 130, 40))
            self.assertFalse(check("点击保存", [button(), other], 5, 5).matched)
        self.assertFalse(check("保存", [button(), button("其他\n工具")], 5, 5).matched)

    def test_preview_requests(self):
        for q in ["找到", "我想", "找到保存", "我想保存", "请不要保存", "别点保存"]:
            self.assertEqual(check(q, [button(q)], 1, 1).reason, "preview_only")
        self.assertTrue(check("我想点一下保存", [button()], 1, 1).matched)

    def test_bounds_and_types(self):
        for x in [-1, 2.0, True, None, "2"]:
            self.assertFalse(check("保存", [button()], x, 1).matched)
        self.assertEqual(check("保存", [button()], 40, 1, size=(40, 30)).reason, "out_of_bounds")

    def test_recheck(self):
        old = check("保存", [button()], 20, 10).target
        self.assertTrue(check("保存", [button()], 20, 10, previous=old).matched)
        moved = button(box=(1, 0, 81, 30))
        self.assertEqual(check("保存", [moved], 20, 10, previous=old).reason, "target_changed")
        self.assertFalse(check("保存", [button()], 1, 1, previous=True).matched)


if __name__ == "__main__":
    unittest.main()
