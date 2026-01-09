"""
Video generation module for AudioSaR
Creates animated waveform visualizations using SeeWav or FFmpeg showwaves
"""

import os
import sys
import subprocess
from pydub import AudioSegment


def generate_video_seewav(audio_path, output_video_path, video_width=1920, video_height=1080, fps=30):
    """
    Generate video with animated waveform visualization using SeeWav

    Args:
        audio_path: Path to audio file
        output_video_path: Path to save output video
        video_width: Video width in pixels
        video_height: Video height in pixels
        fps: Frames per second for animation

    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        # Check if SeeWav is available
        try:
            subprocess.run([sys.executable, '-m', 'seewav', '--help'],
                          capture_output=True,
                          check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False, "SeeWav not found. Please install seewav to generate videos."

        # Generate video using SeeWav
        seewav_cmd = [
            sys.executable, '-m', 'seewav',
            audio_path,
            output_video_path,
            '-r', str(fps),
            '-W', str(video_width),
            '-H', str(video_height),
            '-B', '100',
            '-c', '0.0,1.0,1.0'  # Cyan in RGB (0-1 range)
        ]

        print(f"Generating waveform video with SeeWav...")

        # Run SeeWav
        result = subprocess.run(
            seewav_cmd,
            capture_output=True,
            text=True
        )

        # Check if video was created successfully
        if result.returncode != 0:
            return False, f"SeeWav error: {result.stderr}"

        if not os.path.exists(output_video_path):
            return False, "Video file was not created"

        return True, f"Video generated successfully: {os.path.basename(output_video_path)}"

    except Exception as e:
        return False, f"Error generating video: {str(e)}"


def generate_video_ffmpeg_showwaves(audio_path, output_video_path, video_width=1920, video_height=1080, fps=30,
                                   mode='line', scale='lin', colors='cyan', draw='scale'):
    """
    Generate video with animated waveform visualization using FFmpeg showwaves

    Args:
        audio_path: Path to audio file
        output_video_path: Path to save output video
        video_width: Video width in pixels
        video_height: Video height in pixels
        fps: Frames per second for animation
        mode: Visualization mode ('line', 'point', 'p2p', 'cline')
        scale: Amplitude scale ('lin', 'sqrt', 'cbrt', 'log')
        colors: Waveform color (color name or hex)
        draw: Drawing mode ('scale', 'full')

    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        # Check if FFmpeg is available
        try:
            subprocess.run(['ffmpeg', '-version'],
                          capture_output=True,
                          check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False, "FFmpeg not found. Please install FFmpeg to generate videos."

        print(f"Generating waveform video with FFmpeg showwaves (mode={mode}, scale={scale})...")

        # Generate video using FFmpeg showwaves filter
        # showwaves parameters:
        # mode: line (connected line), point (dots), p2p (peak-to-peak), cline (centered line)
        # s: video size (WIDTHxHEIGHT)
        # colors: waveform color
        # scale: amplitude scaling (lin=linear, sqrt=square root, cbrt=cube root, log=logarithmic)
        # draw: scale (waveform scaled to frame) or full (waveform scrolls)
        # rate: frame rate

        ffmpeg_cmd = [
            'ffmpeg',
            '-i', audio_path,
            '-filter_complex',
            f'[0:a]showwaves=s={video_width}x{video_height}:mode={mode}:colors={colors}:scale={scale}:draw={draw}:rate={fps}[v]',
            '-map', '[v]',
            '-map', '0:a',
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-pix_fmt', 'yuv420p',
            '-c:a', 'aac',
            '-b:a', '192k',
            '-y',
            output_video_path
        ]

        # Run FFmpeg
        result = subprocess.run(
            ffmpeg_cmd,
            capture_output=True,
            text=True
        )

        # Check if video was created successfully
        if result.returncode != 0:
            return False, f"FFmpeg error: {result.stderr}"

        if not os.path.exists(output_video_path):
            return False, "Video file was not created"

        return True, f"Video generated successfully: {os.path.basename(output_video_path)}"

    except Exception as e:
        return False, f"Error generating video: {str(e)}"


def generate_video(audio_path, output_video_path, waveform_image_path=None,
                   video_width=1920, video_height=1080, fps=30, method='seewav',
                   ffmpeg_mode='line', ffmpeg_scale='lin', ffmpeg_colors='cyan', ffmpeg_draw='scale'):
    """
    Generate video with animated waveform visualization

    Args:
        audio_path: Path to audio file
        output_video_path: Path to save output video
        waveform_image_path: Unused (kept for compatibility)
        video_width: Video width in pixels
        video_height: Video height in pixels
        fps: Frames per second for animation
        method: Video generation method ('seewav' or 'ffmpeg')
        ffmpeg_mode: FFmpeg showwaves mode (only used if method='ffmpeg')
        ffmpeg_scale: FFmpeg amplitude scale (only used if method='ffmpeg')
        ffmpeg_colors: FFmpeg waveform color (only used if method='ffmpeg')
        ffmpeg_draw: FFmpeg draw mode (only used if method='ffmpeg')

    Returns:
        tuple: (success: bool, message: str)
    """
    if method == 'ffmpeg':
        return generate_video_ffmpeg_showwaves(audio_path, output_video_path, video_width, video_height, fps,
                                               ffmpeg_mode, ffmpeg_scale, ffmpeg_colors, ffmpeg_draw)
    else:
        return generate_video_seewav(audio_path, output_video_path, video_width, video_height, fps)


def get_video_filename(audio_filename, output_dir, avoid_overwrite=True):
    """
    Generate a filename for video output

    Args:
        audio_filename: Original audio file name
        output_dir: Output directory path
        avoid_overwrite: If True, append counter to avoid overwriting existing files

    Returns:
        str: Full path to output video file
    """
    # Remove _processed suffix if present and change extension to .mp4
    name = os.path.splitext(audio_filename)[0]
    if name.endswith('_processed'):
        name = name[:-10]  # Remove '_processed'

    base_output_name = f"{name}_video.mp4"
    output_path = os.path.join(output_dir, base_output_name)

    if avoid_overwrite:
        counter = 1
        while os.path.exists(output_path):
            output_name = f"{name}_video_{counter}.mp4"
            output_path = os.path.join(output_dir, output_name)
            counter += 1

    return output_path


def get_video_duration(video_path):
    """
    Get the duration of a video file in seconds

    Args:
        video_path: Path to video file

    Returns:
        float: Duration in seconds, or None if error
    """
    try:
        # Use ffprobe to get video duration
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            video_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            return float(result.stdout.strip())
        return None
    except Exception as e:
        print(f"Error getting video duration: {e}")
        return None
