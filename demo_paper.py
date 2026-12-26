"""A deterministic one-page PDF invented for the local walkthrough."""
def build():
    lines = [
        (15, 52, 564, "BYLINESCOPE    /    FICTIONAL EXAMPLE"),
        (23, 52, 506, "Timing a paper aeroplane"),
        (13, 52, 476, "Ada Demo *     Bo Example *     Cy Fixture"),
        (11, 52, 446, "Paper Airfield Laboratory, Imaginary Campus"),
        (12, 52, 390, "Table 1. Two flights per design, in seconds"),
        (12, 52, 350, "Design             Left             Right             Mean"),
        (12, 52, 318, "Kite                  3.0                5.0                  4.0"),
        (12, 52, 288, "Glider               2.0                6.0                  4.8"),
        (11, 52, 202, "Try the Glider row. Check the units and weighting before interpreting it."),
        (10, 52, 110, "* Ada Demo and Bo Example contributed equally."),
        (10, 52, 90, "Corresponding author: Cy Fixture, fixture@example.invalid"),
        (9, 52, 42, "Synthetic data for software testing. No real people, results or publications.")
    ]
    return _page(lines)


def _page(lines):
    """Build a local fixture from hard-coded ASCII labels."""
    stream = "".join(f"BT /F1 {pt} Tf {x} {y} Td ({text}) Tj ET\n"
                     for pt, x, y, text in lines).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 510 640] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream"
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    index = [b"0000000000 65535 f \n"]
    for n, obj in enumerate(objects, 1):
        index.append(b"%010d 00000 n \n" % len(pdf))
        pdf.extend(b"%d 0 obj\n" % n + obj + b"\nendobj\n")
    offset = len(pdf)
    pdf.extend(b"xref\n0 6\n" + b"".join(index))
    pdf.extend(b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % offset)
    return bytes(pdf)
