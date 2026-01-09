import streamlit as st
import os
from pathlib import Path
from audio_processor import (
    process_audio,
    get_audio_duration,
    get_processed_filename
)
from video_generator import (
    generate_video,
    get_video_filename,
    get_video_duration
)

# Constants
INPUT_AUDIO_DIR = "input_audio"
OUTPUT_AUDIO_DIR = "output_audio"
OUTPUT_VIDEO_DIR = "output_videos"
MAX_FILE_SIZE_MB = 100
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = [".mp3", ".wav", ".m4a", ".aac"]

# Default effect values
DEFAULT_PITCH_SHIFT = -2  # semitones (down-pitch for lo-fi)
DEFAULT_REVERB_ROOM_SIZE = 0.5
DEFAULT_REVERB_WET_LEVEL = 0.3
DEFAULT_NORMALIZE = True
DEFAULT_TARGET_DB = -14.0  # dBFS

# Default video settings
DEFAULT_VIDEO_WIDTH = 1920
DEFAULT_VIDEO_HEIGHT = 1080
DEFAULT_BG_COLOR = '#0a0a0a'
DEFAULT_WAVE_COLOR = '#00ffff'

# Create directories if they don't exist
Path(INPUT_AUDIO_DIR).mkdir(exist_ok=True)
Path(OUTPUT_AUDIO_DIR).mkdir(exist_ok=True)
Path(OUTPUT_VIDEO_DIR).mkdir(exist_ok=True)

def get_file_size_mb(file_path):
    """Get file size in MB"""
    size_bytes = os.path.getsize(file_path)
    return size_bytes / (1024 * 1024)

def get_uploaded_files():
    """Get list of files in input_audio directory"""
    if not os.path.exists(INPUT_AUDIO_DIR):
        return []
    files = os.listdir(INPUT_AUDIO_DIR)
    return sorted([f for f in files if os.path.isfile(os.path.join(INPUT_AUDIO_DIR, f))])

def get_processed_files():
    """Get list of files in output_audio directory"""
    if not os.path.exists(OUTPUT_AUDIO_DIR):
        return []
    files = os.listdir(OUTPUT_AUDIO_DIR)
    return sorted([f for f in files if os.path.isfile(os.path.join(OUTPUT_AUDIO_DIR, f))])

def get_video_files():
    """Get list of files in output_videos directory"""
    if not os.path.exists(OUTPUT_VIDEO_DIR):
        return []
    files = os.listdir(OUTPUT_VIDEO_DIR)
    return sorted([f for f in files if os.path.isfile(os.path.join(OUTPUT_VIDEO_DIR, f)) and f.endswith('.mp4')])

def delete_file(filename, directory):
    """Delete a file from specified directory"""
    file_path = os.path.join(directory, filename)
    if os.path.exists(file_path):
        os.remove(file_path)
        return True
    return False

def format_duration(seconds):
    """Format duration in seconds to MM:SS"""
    if seconds is None:
        return "N/A"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"

# Page configuration
st.set_page_config(
    page_title="AudioSaR - Audio & Video Pipeline",
    page_icon="🎵",
    layout="wide"
)

# Sidebar - Audio Processing Controls
st.sidebar.header("🎛️ Audio Effects")
st.sidebar.markdown("Adjust processing parameters")

pitch_shift = st.sidebar.slider(
    "Pitch Shift (semitones)",
    min_value=-6,
    max_value=6,
    value=DEFAULT_PITCH_SHIFT,
    step=1,
    help="Negative values = lower pitch (lo-fi effect)"
)

st.sidebar.divider()

reverb_room_size = st.sidebar.slider(
    "Reverb Room Size",
    min_value=0.0,
    max_value=1.0,
    value=DEFAULT_REVERB_ROOM_SIZE,
    step=0.05,
    help="Size of the reverb space"
)

reverb_wet_level = st.sidebar.slider(
    "Reverb Wet Level",
    min_value=0.0,
    max_value=1.0,
    value=DEFAULT_REVERB_WET_LEVEL,
    step=0.05,
    help="Amount of reverb effect (0=dry, 1=wet)"
)

st.sidebar.divider()

normalize_audio = st.sidebar.checkbox(
    "Normalize Volume",
    value=DEFAULT_NORMALIZE,
    help="Adjust volume to consistent level"
)

target_db = DEFAULT_TARGET_DB
if normalize_audio:
    target_db = st.sidebar.slider(
        "Target Volume (dBFS)",
        min_value=-20,
        max_value=-3,
        value=int(DEFAULT_TARGET_DB),
        step=1,
        help="Target loudness level"
    )

st.sidebar.divider()
st.sidebar.info("💡 Tip: Adjust audio parameters, then switch between tabs to process and generate videos")

# Header
st.title("🎵 AudioSaR - Audio & Video Pipeline")
st.markdown("Process audio with lo-fi effects and generate waveform videos for YouTube")

# Create tabs
tab1, tab2 = st.tabs(["🎧 Audio Processing", "🎬 Video Generation"])

# ==================== TAB 1: AUDIO PROCESSING ====================
with tab1:
    # File upload section
    st.header("📤 Upload Audio Files")
    uploaded_files = st.file_uploader(
        "Choose audio files",
        type=["mp3", "wav", "m4a", "aac"],
        accept_multiple_files=True,
        help=f"Supported formats: {', '.join(ALLOWED_EXTENSIONS)} | Max size: {MAX_FILE_SIZE_MB} MB per file"
    )

    # Handle file uploads
    if uploaded_files:
        for uploaded_file in uploaded_files:
            # Check file size
            if uploaded_file.size > MAX_FILE_SIZE_BYTES:
                st.error(f"❌ {uploaded_file.name} is too large ({uploaded_file.size / (1024 * 1024):.2f} MB). Max size is {MAX_FILE_SIZE_MB} MB.")
                continue

            # Save file
            file_path = os.path.join(INPUT_AUDIO_DIR, uploaded_file.name)
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.success(f"✅ {uploaded_file.name} uploaded successfully!")

    st.divider()

    # Uploaded files and processing section
    st.header("🎧 Uploaded Files - Ready to Process")

    files = get_uploaded_files()

    if not files:
        st.info("No audio files uploaded yet. Upload files above to get started.")
    else:
        # Batch processing button
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.write(f"Total files: **{len(files)}**")
        with col2:
            if st.button("🔄 Process All Files", use_container_width=True, type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                success_count = 0
                error_count = 0

                for i, filename in enumerate(files):
                    status_text.text(f"Processing {i+1}/{len(files)}: {filename}")
                    input_path = os.path.join(INPUT_AUDIO_DIR, filename)
                    output_path = get_processed_filename(filename, OUTPUT_AUDIO_DIR)

                    success, message = process_audio(
                        input_path, output_path,
                        pitch_shift, reverb_room_size, reverb_wet_level,
                        normalize_audio, float(target_db)
                    )

                    if success:
                        success_count += 1
                    else:
                        error_count += 1

                    progress_bar.progress((i + 1) / len(files))

                status_text.empty()
                progress_bar.empty()

                if success_count > 0:
                    st.success(f"✅ Successfully processed {success_count}/{len(files)} files!")
                if error_count > 0:
                    st.warning(f"⚠️ {error_count} file(s) failed to process")

                st.rerun()

        st.divider()

        # File table header
        col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])
        with col1:
            st.markdown("**Filename**")
        with col2:
            st.markdown("**Format**")
        with col3:
            st.markdown("**Size**")
        with col4:
            st.markdown("**Duration**")
        with col5:
            st.markdown("**Preview**")
        with col6:
            st.markdown("**Actions**")

        st.divider()

        # Display each file
        for filename in files:
            file_path = os.path.join(INPUT_AUDIO_DIR, filename)
            file_extension = os.path.splitext(filename)[1]
            file_size_mb = get_file_size_mb(file_path)
            duration = get_audio_duration(file_path)

            col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])

            with col1:
                st.text(filename)
            with col2:
                st.text(file_extension.upper())
            with col3:
                st.text(f"{file_size_mb:.1f} MB")
            with col4:
                st.text(format_duration(duration))
            with col5:
                # Audio player
                with open(file_path, "rb") as audio_file:
                    audio_bytes = audio_file.read()
                    st.audio(audio_bytes, format=f"audio/{file_extension[1:]}")
            with col6:
                # Process button
                if st.button("▶️", key=f"process_{filename}", help=f"Process {filename}"):
                    input_path = os.path.join(INPUT_AUDIO_DIR, filename)
                    output_path = get_processed_filename(filename, OUTPUT_AUDIO_DIR)

                    with st.spinner(f"Processing {filename}..."):
                        success, message = process_audio(
                            input_path, output_path,
                            pitch_shift, reverb_room_size, reverb_wet_level,
                            normalize_audio, float(target_db)
                        )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                # Delete button
                if st.button("🗑️", key=f"delete_{filename}", help=f"Delete {filename}"):
                    if delete_file(filename, INPUT_AUDIO_DIR):
                        st.success(f"Deleted {filename}")
                        st.rerun()
                    else:
                        st.error(f"Failed to delete {filename}")

    st.divider()

    # Processed files section
    st.header("✨ Processed Files")

    processed_files = get_processed_files()

    if not processed_files:
        st.info("No processed files yet. Process some files above to see them here.")
    else:
        st.write(f"Total processed files: **{len(processed_files)}**")

        st.divider()

        # Processed files table header
        col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])
        with col1:
            st.markdown("**Filename**")
        with col2:
            st.markdown("**Format**")
        with col3:
            st.markdown("**Size**")
        with col4:
            st.markdown("**Duration**")
        with col5:
            st.markdown("**Preview**")
        with col6:
            st.markdown("**Actions**")

        st.divider()

        # Display each processed file
        for filename in processed_files:
            file_path = os.path.join(OUTPUT_AUDIO_DIR, filename)
            file_extension = os.path.splitext(filename)[1]
            file_size_mb = get_file_size_mb(file_path)
            duration = get_audio_duration(file_path)

            col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])

            with col1:
                st.text(filename)
            with col2:
                st.text(file_extension.upper())
            with col3:
                st.text(f"{file_size_mb:.1f} MB")
            with col4:
                st.text(format_duration(duration))
            with col5:
                # Audio player
                with open(file_path, "rb") as audio_file:
                    audio_bytes = audio_file.read()
                    st.audio(audio_bytes, format=f"audio/{file_extension[1:]}")
            with col6:
                # Download button
                with open(file_path, "rb") as file:
                    st.download_button(
                        label="⬇️",
                        data=file,
                        file_name=filename,
                        mime=f"audio/{file_extension[1:]}",
                        key=f"download_{filename}",
                        help=f"Download {filename}"
                    )

                # Delete button
                if st.button("🗑️", key=f"delete_processed_{filename}", help=f"Delete {filename}"):
                    if delete_file(filename, OUTPUT_AUDIO_DIR):
                        st.success(f"Deleted {filename}")
                        st.rerun()
                    else:
                        st.error(f"Failed to delete {filename}")

# ==================== TAB 2: VIDEO GENERATION ====================
with tab2:
    st.header("🎬 Video Generation")
    st.markdown("Generate waveform videos from processed audio files")

    # Video generation method selector
    st.subheader("🎨 Visualization Style")
    video_method = st.radio(
        "Choose visualization method:",
        options=["seewav", "ffmpeg"],
        format_func=lambda x: "🎵 SeeWav (Bar Visualization - Slower, Better Quality)" if x == "seewav" else "⚡ FFmpeg ShowWaves (Line Visualization - Fast)",
        horizontal=True,
        help="SeeWav creates animated bar visualizations (takes longer). FFmpeg creates scrolling waveform lines (much faster)."
    )

    # FFmpeg customization options (only show when FFmpeg is selected)
    if video_method == 'ffmpeg':
        st.subheader("⚙️ FFmpeg Customization")
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            ffmpeg_mode = st.selectbox(
                "Wave Mode",
                options=["line", "point", "p2p", "cline"],
                help="line=connected line, point=dots, p2p=peak-to-peak bars, cline=centered line"
            )

        with col2:
            ffmpeg_scale = st.selectbox(
                "Amplitude Scale",
                options=["lin", "sqrt", "cbrt", "log"],
                help="lin=linear, sqrt=square root, cbrt=cube root, log=logarithmic"
            )

        with col3:
            ffmpeg_colors = st.selectbox(
                "Wave Color",
                options=["cyan", "green", "red", "yellow", "magenta", "white", "orange"],
                help="Color of the waveform visualization"
            )

        with col4:
            ffmpeg_draw = st.selectbox(
                "Draw Mode",
                options=["scale", "full"],
                help="scale=waveform scaled to frame, full=waveform scrolls horizontally"
            )
    else:
        # Default values when SeeWav is selected
        ffmpeg_mode = "line"
        ffmpeg_scale = "lin"
        ffmpeg_colors = "cyan"
        ffmpeg_draw = "scale"

    st.divider()

    processed_files = get_processed_files()

    if not processed_files:
        st.warning("⚠️ No processed audio files available. Please process some audio files in the Audio Processing tab first.")
    else:
        # Batch video generation button
        col1, col2 = st.columns([2, 1])
        with col1:
            st.write(f"Available processed files: **{len(processed_files)}**")
        with col2:
            if st.button("🎬 Generate All Videos", use_container_width=True, type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                success_count = 0
                error_count = 0

                for i, filename in enumerate(processed_files):
                    status_text.text(f"Generating video {i+1}/{len(processed_files)}: {filename}")
                    audio_path = os.path.join(OUTPUT_AUDIO_DIR, filename)
                    video_path = get_video_filename(filename, OUTPUT_VIDEO_DIR)

                    success, message = generate_video(
                        audio_path,
                        video_path,
                        video_width=DEFAULT_VIDEO_WIDTH,
                        video_height=DEFAULT_VIDEO_HEIGHT,
                        method=video_method,
                        ffmpeg_mode=ffmpeg_mode,
                        ffmpeg_scale=ffmpeg_scale,
                        ffmpeg_colors=ffmpeg_colors,
                        ffmpeg_draw=ffmpeg_draw
                    )

                    if success:
                        success_count += 1
                    else:
                        error_count += 1

                    progress_bar.progress((i + 1) / len(processed_files))

                status_text.empty()
                progress_bar.empty()

                if success_count > 0:
                    st.success(f"✅ Successfully generated {success_count}/{len(processed_files)} videos!")
                if error_count > 0:
                    st.warning(f"⚠️ {error_count} video(s) failed to generate")

                st.rerun()

        st.divider()

        # Source audio files table header
        st.subheader("📁 Processed Audio Files - Ready for Video")
        col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])
        with col1:
            st.markdown("**Filename**")
        with col2:
            st.markdown("**Format**")
        with col3:
            st.markdown("**Size**")
        with col4:
            st.markdown("**Duration**")
        with col5:
            st.markdown("**Preview**")
        with col6:
            st.markdown("**Actions**")

        st.divider()

        # Display each processed audio file with video generation option
        for filename in processed_files:
            file_path = os.path.join(OUTPUT_AUDIO_DIR, filename)
            file_extension = os.path.splitext(filename)[1]
            file_size_mb = get_file_size_mb(file_path)
            duration = get_audio_duration(file_path)

            col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])

            with col1:
                st.text(filename)
            with col2:
                st.text(file_extension.upper())
            with col3:
                st.text(f"{file_size_mb:.1f} MB")
            with col4:
                st.text(format_duration(duration))
            with col5:
                # Audio player
                with open(file_path, "rb") as audio_file:
                    audio_bytes = audio_file.read()
                    st.audio(audio_bytes, format=f"audio/{file_extension[1:]}")
            with col6:
                # Generate video button
                if st.button("🎬", key=f"generate_video_{filename}", help=f"Generate video for {filename}"):
                    audio_path = os.path.join(OUTPUT_AUDIO_DIR, filename)
                    video_path = get_video_filename(filename, OUTPUT_VIDEO_DIR)

                    with st.spinner(f"Generating video for {filename}..."):
                        success, message = generate_video(
                            audio_path,
                            video_path,
                            video_width=DEFAULT_VIDEO_WIDTH,
                            video_height=DEFAULT_VIDEO_HEIGHT,
                            method=video_method,
                            ffmpeg_mode=ffmpeg_mode,
                            ffmpeg_scale=ffmpeg_scale,
                            ffmpeg_colors=ffmpeg_colors,
                            ffmpeg_draw=ffmpeg_draw
                        )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

    st.divider()

    # Generated videos section
    st.subheader("✨ Generated Videos")

    video_files = get_video_files()

    if not video_files:
        st.info("No videos generated yet. Generate videos from processed audio files above.")
    else:
        st.write(f"Total generated videos: **{len(video_files)}**")

        st.divider()

        # Video files table header
        col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])
        with col1:
            st.markdown("**Filename**")
        with col2:
            st.markdown("**Format**")
        with col3:
            st.markdown("**Size**")
        with col4:
            st.markdown("**Duration**")
        with col5:
            st.markdown("**Preview**")
        with col6:
            st.markdown("**Actions**")

        st.divider()

        # Display each video file
        for filename in video_files:
            file_path = os.path.join(OUTPUT_VIDEO_DIR, filename)
            file_extension = os.path.splitext(filename)[1]
            file_size_mb = get_file_size_mb(file_path)
            duration = get_video_duration(file_path)

            col1, col2, col3, col4, col5, col6 = st.columns([3, 1.5, 1, 1.5, 1, 1])

            with col1:
                st.text(filename)
            with col2:
                st.text(file_extension.upper())
            with col3:
                st.text(f"{file_size_mb:.1f} MB")
            with col4:
                st.text(format_duration(duration))
            with col5:
                # Video player
                with open(file_path, "rb") as video_file:
                    video_bytes = video_file.read()
                    st.video(video_bytes)
            with col6:
                # Download button
                with open(file_path, "rb") as file:
                    st.download_button(
                        label="⬇️",
                        data=file,
                        file_name=filename,
                        mime="video/mp4",
                        key=f"download_video_{filename}",
                        help=f"Download {filename}"
                    )

                # Delete button
                if st.button("🗑️", key=f"delete_video_{filename}", help=f"Delete {filename}"):
                    if delete_file(filename, OUTPUT_VIDEO_DIR):
                        st.success(f"Deleted {filename}")
                        st.rerun()
                    else:
                        st.error(f"Failed to delete {filename}")

# Footer
st.divider()
st.markdown("**AudioSaR Pipeline** | Process audio → Generate videos → Ready for YouTube upload")
