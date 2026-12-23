"""Verify signed return-path evidence without allowing raster DSP export."""
from hashlib import sha256
from io import BytesIO
import json
import unittest

from PIL import Image,ImageDraw

from circuit2dsp.active_feedback import audit_feedback
from circuit2dsp.inspection import inspect_drawing
from scripts.check_factory_matrix import draw_forms,K


class ActiveFeedbackTest(unittest.TestCase):
    def test_rasters_follow_printed_signs_and_native_return_pin(self):
        native=json.loads((K/"sallen_key_native.json").read_text())
        for stem in ("sallen_key","sallen_key_swapped"):
            pins=native[stem]["nets"]["/OUT"]
            expected="inverting" if "O1.minus" in pins else "noninverting"
            self.assertIn("O1.out",pins)
            self.assertNotIn("O1."+("plus" if expected=="inverting" else "minus"),pins)
            for form,_,data in list(draw_forms(K/(stem+".pdf")))[1:]:
                with self.subTest(stem=stem,form=form):
                    report=inspect_drawing(data)
                    self.assertEqual(report["sha256"],sha256(data).hexdigest())
                    self.assertEqual(report["status"],"needs_review")
                    self.assertNotIn("netlist",report)
                    feedback=report["feedback_evidence"]
                    self.assertEqual(feedback["status"],"return_path_only")
                    self.assertEqual(feedback["return_input"],expected)
                    self.assertEqual(feedback["path"][0],feedback["contacts"]["output"])
                    self.assertEqual(feedback["path"][-1],feedback["contacts"][expected])

    def test_open_loop_missing_sign_and_no_color_produce_no_evidence(self):
        _,_,canonical=list(draw_forms(K/"sallen_key.pdf"))[2]
        image=Image.open(BytesIO(canonical)).convert("RGB")
        result=audit_feedback(image)
        self.assertIsNotNone(result)
        self.assertIsNone(audit_feedback(image.convert("L")))
        opened=image.copy()
        a,b=result["path"][2:4]
        x,y=(a[0]+b[0])//2,(a[1]+b[1])//2
        ImageDraw.Draw(opened).rectangle((x-6,y-7,x+6,y+7),fill="white")
        self.assertIsNone(audit_feedback(opened))
        no_sign=image.copy()
        x,y,_,_=result["symbol_bounds"]
        ImageDraw.Draw(no_sign).rectangle((x+3,y+5,x+10,y+16),fill="white")
        self.assertIsNone(audit_feedback(no_sign))
