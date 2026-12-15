"""ลำดับไฟล์แบบที่คนเข้าใจ: "เสียง 2" มาก่อน "เสียง 10" และ "Recording" มาก่อน "Recording (2)" """
import os, re


def natural(path):
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    return [int(x) if i % 2 else x for i, x in enumerate(re.split(r'([0-9]+)', stem))], os.path.basename(path)
