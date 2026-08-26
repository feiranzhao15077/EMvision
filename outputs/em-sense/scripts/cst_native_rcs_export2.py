# -*- coding: utf-8 -*-
"""CST 原生 RCS 导出（终版）：极坐标图 + ASCIIExport，θ=90、φ=0..350、10° 步进。

逐频点：打开 rcs_f{6|8|10.01|12|14}.cst → 画 polar RCS 图 → SelectTreeItem →
ASCIIExport 导出（列含 Abs(RCS)[dB(m^2)]）。
"""

import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from cst.interface import DesignEnvironment

CST_WORK = r"D:\cst_work"
FREQS = [6.0, 8.0, 10.01, 12.0, 14.0]


def fstr(f):
    s = ("%.4f" % f).rstrip("0").rstrip(".")
    return "10.01" if f == 10.01 else s


def main():
    de = DesignEnvironment.new()
    de.set_quiet_mode(True)
    try:
        for f in FREQS:
            fkey = fstr(f)
            cst = os.path.join(CST_WORK, "rcs_f%s.cst" % fkey)
            out = os.path.join(CST_WORK, "native_rcs_%s.txt" % fkey)
            proj = None
            try:
                proj = de.open_project(cst)
                m3d = proj.model3d
                trees = m3d.get_tree_items() or []
                cands = [x for x in trees if x.startswith("Farfields\\")
                         and (fkey + " [pw]") in x]
                tree = cands[0] if cands else \
                    r"Farfields\farfield (f=%s) [pw]" % fkey
                plot_vba = "\n".join([
                    'With FarfieldPlot',
                    '  .Reset',
                    '  .Plottype "Polar"',
                    '  .SetPlotMode "rcs"',
                    '  .Vary "phi"',
                    '  .Theta 90',
                    '  .Step 10',
                    '  .SetFrequency "%s"' % fkey,
                    '  .SetScaleLinear "False"',
                    '  .DBUnit "0"',
                    '  .SetLogRange "40"',
                    '  .Plot',
                    'End With',
                ])
                m3d.SelectTreeItem(tree)
                m3d.add_to_history("polar rcs plot %s" % fkey, plot_vba)
                exp_vba = "\n".join([
                    'With ASCIIExport',
                    '  .Reset',
                    '  .FileName "%s"' % out,
                    '  .Mode "FixedWidth"',
                    '  .SetfileType "ascii"',
                    '  .Execute',
                    'End With',
                ])
                m3d.add_to_history("native ascii export %s" % fkey, exp_vba)
                print("freq %s exported -> %s" % (fkey, out))
            except Exception as e:
                print("freq %s ERROR: %s: %s" % (fkey, type(e).__name__, e))
            finally:
                if proj is not None:
                    try:
                        proj.close()
                    except Exception:
                        pass
    finally:
        try:
            de.close()
        except Exception:
            pass
    print("EXPORT DONE")


if __name__ == "__main__":
    main()
