"""Small helpers for driving SolidWorks through COM (pywin32, late binding). Units are metres."""
import win32com.client as wc, pythoncom, os, time
from win32com.client import VARIANT

NULL = VARIANT(pythoncom.VT_DISPATCH, None)
I4 = lambda: VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)


def app():
    sw = wc.Dispatch("SldWorks.Application")
    sw.Visible = True
    return sw


def new_part(sw):
    tpl = sw.GetUserPreferenceStringValue(8)
    return sw.NewDocument(tpl, 0, 0, 0)


def select(doc, name, typ, x=0, y=0, z=0, append=False):
    return doc.Extension.SelectByID2(name, typ, x, y, z, append, 0, NULL, 0)


def rect_sketch(doc, plane, w, h, cx=0, cy=0):
    select(doc, plane, "PLANE")
    doc.SketchManager.InsertSketch(True)
    doc.SketchManager.CreateCornerRectangle(cx - w / 2, cy - h / 2, 0, cx + w / 2, cy + h / 2, 0)
    doc.SketchManager.InsertSketch(True)


def extrude(doc, depth, flip=False):
    fm = doc.FeatureManager
    return fm.FeatureExtrusion2(True, flip, False, 0, 0, depth, 0, False, False, False, False, 0, 0,
                                False, False, False, False, True, True, True, 0, 0, False)


def save(doc, path):
    err, warn = I4(), I4()
    return doc.Extension.SaveAs(path, 0, 1, NULL, err, warn)
