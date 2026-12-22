import shutil
import glob
import os
import tempfile
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image

from packages.core.utils.helios_image_processing import HeliosImageProcessing


# Captured on Python 3.10.22 with NumPy 2.2.6, SciPy 1.15.3, scikit-image 0.25.2, and Pillow 12.3.0.
# Each entry contains (center x, center y, radius), edge fraction, and masked edge count.
EXPECTED_RESULTS: dict[str, tuple[tuple[int, int, int], float, int]] = {
    "ma-20220808-073403-0-raw.jpg": ((636, 372, 370), 0.008764, 3053),
    "ma-20220808-073604-0-raw.jpg": ((636, 374, 374), 0.001520, 541),
    "ma-20220808-105204-1-raw.jpg": ((634, 366, 370), 0.036068, 12565),
    "ma-20220808-133005-1-raw.jpg": ((634, 372, 374), 0.038529, 13714),
    "ma-20220818-072755-0-raw.jpg": ((634, 374, 374), 0.003560, 1267),
    "ma-20220818-081207-0-raw.jpg": ((636, 372, 374), 0.000000, 0),
    "ma-20220818-082953-0-raw.jpg": ((636, 372, 374), 0.000000, 0),
    "ma-20220818-083625-0-raw.jpg": ((636, 372, 374), 0.000000, 0),
    "ma-20220818-094335-0-raw.jpg": ((636, 372, 374), 0.001110, 395),
    "ma-20220818-100258-0-raw.jpg": ((636, 372, 374), 0.001975, 703),
    "mc-20220811-052537-0-raw.jpg": ((660, 360, 366), 0.008584, 2926),
    "mc-20220811-151342-0-raw.jpg": ((662, 358, 362), 0.000000, 0),
    "mc-20220811-153511-0-raw.jpg": ((662, 358, 362), 0.000000, 0),
    "mc-20220811-162033-0-raw.jpg": ((658, 356, 366), 0.027112, 9242),
    "mc-20220811-170100-0-raw.jpg": ((658, 358, 366), 0.007193, 2452),
    "mc-20220815-052632-0-raw.jpg": ((658, 360, 366), 0.000000, 0),
    "mc-20220815-085048-0-raw.jpg": ((662, 360, 362), 0.000000, 0),
    "mc-20220817-152300-0-raw.jpg": ((662, 356, 362), 0.003221, 1074),
}


@pytest.mark.ci
# NumPy 2.2.6 can report spurious matmul warnings with Apple Accelerate on M4 (numpy/numpy#28687).
@pytest.mark.filterwarnings(
    r"ignore:^(divide by zero|overflow|invalid value) encountered in matmul$"
    r":RuntimeWarning:skimage\.color\.colorconv$"
)
def test_helios_image_processing() -> None:
    image_directory = os.path.join(
        os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "data", "helios-v2-images"
    )
    raw_images = sorted(glob.glob(os.path.join(image_directory, "*", "*-raw.jpg")))
    assert {os.path.basename(path) for path in raw_images} == EXPECTED_RESULTS.keys()

    for processed_path in glob.glob(os.path.join(image_directory, "*", "*-processed.jpg")):
        os.remove(processed_path)

    # The archive also writes a brightness-adjusted raw JPEG.
    with tempfile.TemporaryDirectory() as temporary_dir:
        archive = os.path.join(temporary_dir, "archive")
        for raw_path in raw_images:
            expected_circle, expected_fraction, expected_count = EXPECTED_RESULTS[
                os.path.basename(raw_path)
            ]
            image_name = os.path.splitext(os.path.basename(raw_path))[0].removesuffix("-raw")
            with Image.open(raw_path) as image:
                frame = np.array(image.convert("RGB"))
                width, height = image.size

            circle = HeliosImageProcessing.get_lense_position(frame, use_downscaling=True)
            assert circle is not None, f"No lens found in {os.path.basename(raw_path)}"
            assert circle == pytest.approx(expected_circle, rel=0.015, abs=0), os.path.basename(
                raw_path
            )

            # Count pixels in the final mask before the rings, text, and JPEG compression.
            with patch.object(
                HeliosImageProcessing,
                "annotate_processed_image",
                wraps=HeliosImageProcessing.annotate_processed_image,
            ) as annotate:
                edge_fraction = HeliosImageProcessing.get_edge_fraction(
                    frame,
                    station_id=os.path.basename(os.path.dirname(raw_path)),
                    edge_color_threshold=80,
                    target_pixel_brightness=50,
                    lense_circle=circle,
                    save_images_to_archive=True,
                    image_name=image_name,
                    image_directory=archive,
                )
            assert edge_fraction == pytest.approx(expected_fraction, rel=0.03, abs=0), (
                os.path.basename(raw_path)
            )
            annotate.assert_called_once()
            edge_count = np.count_nonzero(annotate.call_args.args[0])
            assert edge_count == pytest.approx(expected_count, rel=0.03, abs=0), os.path.basename(
                raw_path
            )

            processed_path = os.path.join(os.path.dirname(raw_path), f"{image_name}-processed.jpg")
            archived_path = os.path.join(archive, os.path.basename(processed_path))
            assert os.path.isfile(archived_path), (
                f"Helios did not save {os.path.basename(processed_path)}"
            )
            shutil.move(archived_path, processed_path)
            with Image.open(processed_path) as processed_image:
                processed_image.load()
                assert processed_image.format == "JPEG", os.path.basename(processed_path)
                assert processed_image.size == (width, height), os.path.basename(processed_path)
