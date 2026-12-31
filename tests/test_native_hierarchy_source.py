"""Literal native dependency coverage is distinct from contact coverage."""
from unittest import TestCase
from circuit2dsp.native_hierarchy_source import direct_child_files, verify_hierarchy_dependencies


def sheet(name):
    return f'(sheet (property "Sheetfile" "{name}"))'


def source(*parts):
    return ('(kicad_sch ' + ' '.join(parts) + ')').encode()


class NativeHierarchySourceTests(TestCase):
    def test_repeated_instance_and_nested_same_directory(self):
        files = {
            "root.kicad_sch":source(sheet("a.kicad_sch"),sheet("a.kicad_sch")),
            "a.kicad_sch":source(sheet("b.kicad_sch")),
            "b.kicad_sch":source(),
        }
        result=verify_hierarchy_dependencies(files,"root.kicad_sch")
        self.assertEqual((result["reachable_file_count"],result["declared_sheet_instances"]),(3,5))
        self.assertFalse(result["source_certified"])

    def test_ignores_text_and_unplaced_symbol_content(self):
        data=source('(text "(sheet (property \\"Sheetfile\\" \\"other.kicad_sch\\"))")',
                    '(lib_symbols (symbol "X" (sheet (property "Sheetfile" "other.kicad_sch"))))',
                    '(sheet (property "Sheet file" "one.kicad_sch"))')
        self.assertEqual(direct_child_files(data),["one.kicad_sch"])

    def test_refuses_omissions_cycles_extra_and_path_ambiguity(self):
        top="root.kicad_sch"
        for files in (
            {top:source(sheet("missing.kicad_sch"))},
            {top:source(sheet(top))},
            {top:source(), "unreachable.kicad_sch":source()},
            {top:source(sheet("Child.kicad_sch")), "Child.kicad_sch":source(), "child.kicad_sch":source()},
            {top:source(sheet("a.kicad_sch")), "a.kicad_sch":source(sheet(top))},
            *({top:source(sheet(name))} for name in ("../x.kicad_sch","/x.kicad_sch","dir/x.kicad_sch","${ROOT}/x.kicad_sch")),
        ):
            with self.subTest(files=files), self.assertRaises(ValueError):
                verify_hierarchy_dependencies(files,top)

    def test_refuses_malformed_duplicate_and_missing_sheetfile(self):
        for data in (
            b'(kicad_sch', b'(other)', b'(kicad_sch)(kicad_sch)',
            b'(kicad_sch (sheet))',
            source('(sheet (property "Sheetfile" "a.kicad_sch") (property "Sheet file" "b.kicad_sch"))'),
            source('(sheet (property "Sheetfile" a.kicad_sch))'),
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                direct_child_files(data)
