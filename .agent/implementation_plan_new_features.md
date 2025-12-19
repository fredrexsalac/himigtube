# HimigTube New Features Implementation Plan

## 🎯 Goal
Add two new features to HimigTube v1.53 Christmas Edition:
1. **Music to Video** (Feature #3)
2. **Bitrate Changer** (Feature #4)

## 📋 Feature 1: Music to Video
**User Flow:**
1. User uploads an audio/music file (MP3, WAV, etc.)
2. System analyzes the audio file and extracts metadata (artist, title)
3. System searches YouTube for the official music video using API
4. System presents the official music video result to user
5. User clicks download to get the official video file

**Technical Implementation:**
- Frontend: File upload form with audio file validation
- Backend: 
  - Audio metadata extraction (using `mutagen` or `tinytag`)
  - YouTube search for official video (using `yt-dlp` search)
  - Video download functionality
- UI: Results display with thumbnail, title, and download button

## 📋 Feature 2: Bitrate Changer
**User Flow:**
1. User uploads an audio file
2. System analyzes current bitrate and quality
3. User selects desired bitrate/quality:
   - Low Quality: 128 kbps
   - Medium Quality: 192 kbps
   - High Quality: 320 kbps
   - Lossless: FLAC
4. System processes the file using FFmpeg
5. Converted file automatically downloads

**Technical Implementation:**
- Frontend: File upload + bitrate selector dropdown
- Backend:
  - FFmpeg conversion with quality parameters
  - File size estimation before conversion
- UI: Progress bar during conversion, auto-download on completion

## 🎨 UI Updates Needed

### Navigation Tabs (4 total):
1. 🎵 YouTube to MP3 (existing)
2. 📹 Video to MP3 (existing)
3. 🎬 Music to Video (NEW)
4. 🎚️ Bitrate Changer (NEW)

### New HTML Sections:
- `#musicvideoSection` - Music to Video upload/result area
- `#bitrateSection` - Bitrate changer form area

### CSS Updates:
- Grid layout for 4 tabs (currently 2)
- Upload container styles
  - File drop area
  - Bitrate selector dropdown
  - Analysis results display

## 🔧 Backend Routes Needed
```python
# urls.py additions
path('music-to-video/', views.music_to_video, name='music_to_video'),
path('bitrate-changer/', views.bitrate_changer, name='bitrate_changer'),
```

## 📦 Dependencies
- **Existing**: yt-dlp, FFmpeg
- **New**: 
  - `mutagen` or `tinytag` (audio metadata extraction)
  - No new dependencies needed for bitrate change (FFmpeg handles it)

## ⚠️ Current Issue
The home.html file was corrupted during the last edit. Need to:
1. Restore the proper file structure
2. Then add the new tab buttons
3. Then add the two new section forms

## 🔄 Next Steps
1. Fix corrupted home.html structure
2. Add navigation tabs for new features
3. Create upload forms for both features
4. Implement backend processing logic
5. Test file uploads and conversions
