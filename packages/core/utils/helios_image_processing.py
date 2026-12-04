import datetime
import os
from typing import Any, TypeVar, cast

import numpy as np
import skimage
from numpy.typing import NDArray
from PIL import Image, ImageDraw

_dir = os.path.dirname
_PROJECT_DIR = _dir(_dir(_dir(_dir(os.path.abspath(__file__)))))
_LOGS_DIR = os.path.join(_PROJECT_DIR, "logs")
_Scalar = TypeVar("_Scalar", bound=np.generic)


def _require_array(value: object, dtype: type[_Scalar] | np.dtype[_Scalar]) -> NDArray[_Scalar]:
    """Validate an array and its dtype at a library boundary."""
    if isinstance(value, np.ndarray):
        array = cast(NDArray[np.generic], value)
        if np.issubdtype(array.dtype, dtype):
            return cast(NDArray[_Scalar], array)
    raise RuntimeError(f"Expected an image array with dtype {dtype}")


def _indices(value: object) -> tuple[NDArray[np.integer[Any]], NDArray[np.integer[Any]]]:
    """Validate the row and column index arrays returned by a drawing function."""
    if isinstance(value, tuple):
        items = cast(tuple[object, ...], value)
        if len(items) == 2:
            rows, columns = items
            return _require_array(rows, np.integer), _require_array(columns, np.integer)
    raise RuntimeError("Expected a pair of image index arrays")


def _dilate_edges(image: NDArray[_Scalar]) -> NDArray[_Scalar]:
    """Thicken the edges with a disk of radius two pixels."""
    disk = cast(object, skimage.morphology.disk(2))  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
    footprint = _require_array(disk, np.uint8)
    dilated = cast(object, skimage.morphology.dilation(image, footprint))  # pyright: ignore[reportUnknownMemberType]
    return _require_array(dilated, image.dtype)


class HeliosImageProcessing:
    """Class for processing images from the Helios camera.

    See https://tum-esm.github.io/pyra/user-guide/tum-enclosure-and-helios/#what-does-helios-do
    for more information on Helios."""

    @staticmethod
    def _get_lense_crop_contrast(
        image: NDArray[np.floating[Any]],
        cx: float,
        cy: float,
        radius: float,
    ) -> float:
        """Return the absolute difference in mean brightness inside and outside the circle."""

        disk_pixels = cast(
            object,
            skimage.draw.disk((cy, cx), radius, shape=image.shape),  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
        )
        rows, columns = _indices(disk_pixels)
        inner_mask = np.zeros(image.shape, dtype=np.uint8)
        inner_mask[rows, columns] = 1
        outer_mask = np.ones(image.shape, dtype=np.uint8) - inner_mask
        inner_mean = np.sum(image * inner_mask) / np.sum(inner_mask)
        outer_mean = np.sum(image * outer_mask) / np.sum(outer_mask)
        return float(abs(inner_mean - outer_mean))

    @staticmethod
    def get_lense_position(
        frame: NDArray[np.generic],
        use_downscaling: bool = False,
    ) -> tuple[int, int, int] | None:
        """Find the lens circle in an RGB frame, or return None if no circle is found.

        The result is (x, y, radius) in original image pixels, even after downscaling.
        """
        # Convert the frame to grayscale and optionally halve its resolution.
        gray = cast(object, skimage.color.rgb2gray(frame))  # pyright: ignore[reportUnknownMemberType]
        bw_frame = _require_array(gray, np.floating)
        if use_downscaling:
            rescaled = cast(
                object,
                skimage.transform.rescale(bw_frame, 0.5),  # pyright: ignore[reportUnknownMemberType]
            )
            bw_frame = _require_array(rescaled, np.floating)

        # Scale the frame to a mean brightness of 60.
        bw_frame = HeliosImageProcessing._adjust_image_brightness_in_post(bw_frame, 60)

        # Run Canny edge detection.
        canny_result = cast(
            object,
            skimage.feature.canny(  # pyright: ignore[reportUnknownMemberType]
                bw_frame, sigma=7, low_threshold=3, high_threshold=10
            ),
        )
        edges = _require_array(canny_result, np.bool_)

        # Build the range of candidate lens radii from the shorter image dimension.
        image_height = min(bw_frame.shape)
        min_lense_size = round(image_height * 0.5 * 0.45)
        max_lense_size = round(image_height * 0.5 * 1.2)
        lense_radii = np.arange(min_lense_size, max_lense_size, 2, dtype=np.intp)

        # Use the Hough transform to find up to 50 circle candidates.
        hough_result = cast(
            object,
            skimage.transform.hough_circle(edges, lense_radii),  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
        )
        hough_space = _require_array(hough_result, np.floating)
        peaks = cast(
            object,
            skimage.transform.hough_circle_peaks(  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
                hough_space,
                lense_radii,
                min_xdistance=2,
                min_ydistance=2,
                total_num_peaks=50,
            ),
        )
        peak_arrays = cast(tuple[object, ...], peaks)
        if (not isinstance(peaks, tuple)) or (len(peak_arrays) != 4):
            raise RuntimeError("Expected a tuple of four Hough circle peak results")
        _, peak_x, peak_y, peak_radii = peak_arrays
        # scikit-image returns empty float arrays when no peaks are found.
        if _require_array(peak_radii, np.generic).size == 0:
            return None
        cx = _require_array(peak_x, np.integer)
        cy = _require_array(peak_y, np.integer)
        radii = _require_array(peak_radii, np.integer)

        # Rank the circles by the brightness contrast across each perimeter.
        contrasts = [
            HeliosImageProcessing._get_lense_crop_contrast(
                bw_frame, int(cx[i]), int(cy[i]), int(radii[i])
            )
            for i in range(len(radii))
        ]
        contrast_order = sorted(
            range(len(contrasts)),
            key=contrasts.__getitem__,
            reverse=True,
        )

        # Pick the lowest sum of Hough and contrast ranks. Ties favor contrast.
        _, best_circle_index = min(enumerate(contrast_order), key=lambda ranks: sum(ranks))

        # Convert the winning circle to the original image scale.
        multiplier = 2 if use_downscaling else 1
        return (
            int(cx[best_circle_index]) * multiplier,
            int(cy[best_circle_index]) * multiplier,
            int(radii[best_circle_index]) * multiplier,
        )

    @staticmethod
    def annotate_processed_image(
        bw_frame: NDArray[np.integer[Any] | np.floating[Any] | np.bool_],
        edge_fraction: float,
        circle_cx: int,
        circle_cy: int,
        circle_r: int,
    ) -> Image.Image:
        """Return an RGB image with the lens rings, timestamp, and edge percentage."""
        rgb = cast(object, skimage.color.gray2rgb(bw_frame))  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
        rgb_frame = _require_array(rgb, bw_frame.dtype)

        # Draw and thicken both rings, adding the outer one in red and the inner one in blue.
        for channel, radius in ((0, circle_r), (2, round(circle_r * 0.9))):
            ring_pixels = cast(
                object,
                skimage.draw.circle_perimeter(  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
                    circle_cy, circle_cx, radius, shape=bw_frame.shape
                ),
            )
            rows, columns = _indices(ring_pixels)
            circle = np.zeros(bw_frame.shape, dtype=np.uint8)
            circle[rows, columns] = 1
            rgb_frame[:, :, channel] = rgb_frame[:, :, channel] + _dilate_edges(circle)
        rgb_frame[rgb_frame > 1] = 1

        # Convert to an 8-bit image and add the timestamp and edge percentage.
        pil_image = Image.fromarray((rgb_frame * 255).astype(np.uint8))
        draw = ImageDraw.Draw(pil_image)
        draw.text((10, 10), f"{datetime.datetime.now()}", (255, 255, 255), font_size=35)
        draw.text((10, 50), f"{edge_fraction * 100:.2f}%", (255, 255, 255), font_size=35)

        return pil_image

    @staticmethod
    def _adjust_image_brightness_in_post(
        frame: NDArray[np.floating[Any]],
        target_image_brightness: float,
    ) -> NDArray[np.floating[Any]]:
        """Scale a grayscale frame by the ratio of target brightness to its mean."""
        mean_brightness = np.mean(frame)
        scaling_factor = target_image_brightness / mean_brightness
        return _require_array(frame * scaling_factor, np.floating)

    @staticmethod
    def get_edge_fraction(
        rgb_frame: NDArray[np.generic],
        station_id: str,
        edge_color_threshold: int,
        target_pixel_brightness: float,
        lense_circle: tuple[int, int, int],
        save_images_to_archive: bool = False,
        save_current_image: bool = False,
        image_name: str | None = None,
        image_directory: str = os.path.join(_LOGS_DIR, "helios", "%Y%m%d"),
    ) -> float:
        """Measure edge coverage inside 90% of the lens radius in an RGB frame.

        The circle is (x, y, radius) in image pixels. Optionally save the
        brightness-adjusted frame and the annotated edge image as JPEGs.
        """
        # Convert the frame to grayscale.
        gray = cast(object, skimage.color.rgb2gray(rgb_frame))  # pyright: ignore[reportUnknownMemberType]
        bw_frame = _require_array(gray, np.floating)

        # Scale to the target mean brightness and cap pixel values at 255.
        evenly_lit_frame = HeliosImageProcessing._adjust_image_brightness_in_post(
            bw_frame, target_pixel_brightness
        )
        evenly_lit_frame[evenly_lit_frame > 255] = 255

        # Optional downscaling from 1280×720 to 640×360.
        # Using the smaller frame for edge detection also requires scaling the lens circle.
        # downscaled_image = skimage.transform.rescale(evenly_lit_frame, 0.5)

        # Detect edges with Canny and thicken them by dilation.
        canny_result = cast(
            object,
            skimage.feature.canny(  # pyright: ignore[reportUnknownMemberType]
                evenly_lit_frame,
                sigma=7,
                low_threshold=round(edge_color_threshold * (1 / 7) * 0.5),
                high_threshold=round(edge_color_threshold * (1 / 7)),
            ),
        )
        edges = _require_array(canny_result, np.bool_)
        edges_dilated = _dilate_edges(edges).astype(np.uint8)

        # Mask out edges beyond 90% of the lens radius.
        circle_x, circle_y, radius = lense_circle
        inner_radius = radius * 0.9
        inner_mask = np.zeros(evenly_lit_frame.shape, dtype=np.uint8)
        disk_pixels = cast(
            object,
            skimage.draw.disk(  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
                (circle_y, circle_x), inner_radius, shape=evenly_lit_frame.shape
            ),
        )
        rows, columns = _indices(disk_pixels)
        inner_mask[rows, columns] = 1
        edges_dilated = edges_dilated * inner_mask

        # Divide the edge pixel count by the area of the inner circle.
        circle_area = 3.141592 * pow(inner_radius, 2)
        edge_fraction = 0.0
        if circle_area != 0:
            edge_fraction = round(int(np.sum(edges_dilated)) / circle_area, 6)

        # optionally save images to local disk
        if save_images_to_archive or save_current_image:
            now = datetime.datetime.now()
            img_timestamp = now.strftime("%Y%m%d-%H%M%S")

            edge_fraction_str = str(edge_fraction) + ("0" * (8 - len(str(edge_fraction))))
            rgb = cast(
                object,
                skimage.color.gray2rgb(evenly_lit_frame),  # type: ignore[no-untyped-call] # pyright: ignore[reportUnknownMemberType]
            )
            raw_rgb = _require_array(rgb, evenly_lit_frame.dtype)
            raw_image = Image.fromarray(raw_rgb.astype(np.uint8))
            processed_image = HeliosImageProcessing.annotate_processed_image(
                edges_dilated, edge_fraction, *lense_circle
            )

            # used in post-analysis
            if save_images_to_archive:
                img_directory_path = os.path.join(
                    os.path.dirname(image_directory),
                    now.strftime(os.path.basename(image_directory)),
                )
                os.makedirs(img_directory_path, exist_ok=True)
                image_slug = os.path.join(
                    img_directory_path, f"{station_id}-{img_timestamp}-{edge_fraction_str}"
                )
                if image_name is not None:
                    image_slug = os.path.join(img_directory_path, image_name)
                raw_image.save(image_slug + "-raw.jpg")
                processed_image.save(image_slug + "-processed.jpg")

            # used by the UI
            if save_current_image:
                raw_image.save(
                    os.path.join(_LOGS_DIR, "current-helios-view-raw.jpg"),
                )
                processed_image.save(
                    os.path.join(_LOGS_DIR, "current-helios-view-processed.jpg"),
                )

        return edge_fraction
