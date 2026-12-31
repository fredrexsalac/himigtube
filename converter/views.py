from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET
from . import music_pools as pools
from youtubesearchpython import VideosSearch
from django.conf import settings
from django.core.files.storage import default_storage
from django.http import HttpResponse, FileResponse, JsonResponse, StreamingHttpResponse
from django.urls import reverse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import os, uuid, re, requests, subprocess, tempfile, json, shutil, time, random
import yt_dlp

# Monkey patch youtubesearchpython ComponentHandler to avoid TypeError when channel ID is None
from youtubesearchpython.handlers.componenthandler import ComponentHandler
from youtubesearchpython.core.constants import videoElementKey, playlistElementKey

def patched_getVideoComponent(self, element: dict, shelfTitle: str = None) -> dict:
    video = element[videoElementKey]
    component_id = self._getValue(video, ['videoId'])
    channel_id = self._getValue(video, ['ownerText', 'runs', 0, 'navigationEndpoint', 'browseEndpoint', 'browseId'])
    title_val = self._getValue(video, ['title', 'runs', 0, 'text']) or self._getValue(video, ['title', 'simpleText']) or ''
    component = {
        'type':                           'video',
        'id':                              component_id,
        'title':                           title_val,
        'publishedTime':                   self._getValue(video, ['publishedTimeText', 'simpleText']),
        'duration':                        self._getValue(video, ['lengthText', 'simpleText']),
        'viewCount': {
            'text':                        self._getValue(video, ['viewCountText', 'simpleText']),
            'short':                       self._getValue(video, ['shortViewCountText', 'simpleText']),
        },
        'thumbnails':                      self._getValue(video, ['thumbnail', 'thumbnails']),
        'richThumbnail':                   self._getValue(video, ['richThumbnail', 'movingThumbnailRenderer', 'movingThumbnailDetails', 'thumbnails', 0]),
        'descriptionSnippet':              self._getValue(video, ['detailedMetadataSnippets', 0, 'snippetText', 'runs']),
        'channel': {
            'name':                        self._getValue(video, ['ownerText', 'runs', 0, 'text']),
            'id':                          channel_id,
            'thumbnails':                  self._getValue(video, ['channelThumbnailSupportedRenderers', 'channelThumbnailWithLinkRenderer', 'thumbnail', 'thumbnails']),
        },
        'accessibility': {
            'title':                       self._getValue(video, ['title', 'accessibility', 'accessibilityData', 'label']),
            'duration':                    self._getValue(video, ['lengthText', 'accessibility', 'accessibilityData', 'label']),
        },
    }
    component['link'] = f"https://www.youtube.com/watch?v={component_id or ''}"
    component['channel']['link'] = f"https://www.youtube.com/channel/{channel_id or ''}"
    component['shelfTitle'] = shelfTitle
    return component

def patched_getPlaylistComponent(self, element: dict) -> dict:
    playlist = element[playlistElementKey]
    playlist_id = self._getValue(playlist, ['playlistId'])
    channel_id = self._getValue(playlist, ['shortBylineText', 'runs', 0, 'navigationEndpoint', 'browseEndpoint', 'browseId'])
    component = {
        'type':                           'playlist',
        'id':                             playlist_id,
        'title':                          self._getValue(playlist, ['title', 'simpleText']),
        'videoCount':                     self._getValue(playlist, ['videoCount']),
        'channel': {
            'name':                       self._getValue(playlist, ['shortBylineText', 'runs', 0, 'text']),
            'id':                         channel_id,
        },
        'thumbnails':                     self._getValue(playlist, ['thumbnailRenderer', 'playlistVideoThumbnailRenderer', 'thumbnail', 'thumbnails']),
    }
    component['link'] = f"https://www.youtube.com/playlist?list={playlist_id or ''}"
    component['channel']['link'] = f"https://www.youtube.com/channel/{channel_id or ''}"
    return component

ComponentHandler._getVideoComponent = patched_getVideoComponent
ComponentHandler._getPlaylistComponent = patched_getPlaylistComponent


# RapidAPI credentials: environment variables win (set them in the Render dashboard).
# NOTE: the legacy fallback key below was committed publicly in the past. Rotate it
# on RapidAPI, set RAPIDAPI_KEY on Render, then delete this fallback.
RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY") or "52e6b02768msh62880254bc3809fp1f4474jsn915acd488aaa"
RAPIDAPI_HOST = os.environ.get("RAPIDAPI_HOST", "youtube-mp36.p.rapidapi.com")

# A YouTube video ID is always exactly 11 URL-safe characters.
YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
ALLOWED_BITRATES = {"128", "192", "256", "320", "flac"}
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"}
MAX_AUDIO_UPLOAD_BYTES = 50 * 1024 * 1024

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name)

def is_kids_content(title):
    """Filter out kids songs and children's content"""
    if not title:
        return False
    kids_keywords = [
        'kids', 'children', 'nursery', 'rhyme', 'baby', 'toddler', 'preschool',
        'kindergarten', 'cartoon', 'disney junior', 'cocomelon', 'peppa pig',
        'paw patrol', 'bluey', 'sesame street', 'barney', 'dora', 'mickey mouse',
        'educational', 'learning', 'abc song', 'counting', 'alphabet', 'lullaby',
        'bedtime', 'story time', 'finger family', 'wheels on the bus', 'twinkle',
        'old macdonald', 'bingo', 'head shoulders', 'if you\'re happy', 'itsy bitsy'
    ]
    
    title_lower = str(title).lower()
    return any(keyword in title_lower for keyword in kids_keywords)

def is_movie_content(title):
    """Filter out movie trailers, teasers, and movie-related content"""
    if not title:
        return False
    movie_keywords = [
        'trailer', 'teaser', 'official trailer', 'movie trailer', 'film trailer',
        'coming soon', 'sneak peek', 'first look', 'behind the scenes', 'making of',
        'movie clip', 'film clip', 'exclusive clip', 'extended trailer', 'final trailer',
        'international trailer', 'red band trailer', 'green band trailer', 'tv spot',
        'featurette', 'promo', 'preview', 'movie review', 'film review', 'reaction',
        'breakdown', 'analysis', 'explained', 'ending explained', 'easter eggs',
        'deleted scene', 'bloopers', 'gag reel', 'outtakes', 'press conference',
        'interview', 'premiere', 'red carpet', 'movie news', 'casting news'
    ]
    
    title_lower = str(title).lower()
    return any(keyword in title_lower for keyword in movie_keywords)

def is_live_content(title):
    """Filter out live videos and streaming content"""
    if not title:
        return False
    live_keywords = [
        'live', 'livestream', 'live stream', 'streaming', 'stream', 'live now',
        'live performance', 'live concert', 'live show', 'live session',
        'live recording', 'live version', 'live at', 'concert', 'tour',
        'festival', 'live broadcast', 'streaming now', 'going live',
        'live music', 'acoustic session', 'unplugged', 'live acoustic',
        'live cover', 'jam session', 'live rehearsal', 'soundcheck'
    ]
    
    title_lower = str(title).lower()
    return any(keyword in title_lower for keyword in live_keywords)


def _format_seconds_short(seconds) -> str:
    try:
        total = int(round(float(seconds)))
        if total <= 0:
            return 'Unknown'
        minutes, secs = divmod(total, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:d}:{secs:02d}"
    except Exception:
        return 'Unknown'


def search_youtube_videos(query: str, limit: int = 10) -> list[dict]:
    """
    Reliable YouTube search with automatic fallback:
    1) Tries youtube-search-python (fast lightweight scrape)
    2) Automatically falls back to yt-dlp flat ytsearch if VideosSearch fails,
       hits a None-field/httpx error, or returns no results.
    """
    normalized = []

    # Primary: VideosSearch
    try:
        vs = VideosSearch(query, limit=limit)
        raw = vs.result() or {}
        for video in (raw.get('result') or []):
            if not isinstance(video, dict):
                continue
            vid = video.get('id')
            if not vid:
                continue
            title = video.get('title') or ''
            thumbs = video.get('thumbnails') or []
            thumb_url = ''
            if isinstance(thumbs, list) and thumbs and isinstance(thumbs[0], dict):
                thumb_url = thumbs[0].get('url') or ''
            if not thumb_url:
                thumb_url = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            channel_info = video.get('channel') or {}
            channel_name = (channel_info.get('name') if isinstance(channel_info, dict) else '') or 'YouTube'
            duration = video.get('duration') or 'Unknown'
            normalized.append({
                'id': str(vid),
                'title': str(title) if title else 'Unknown Title',
                'duration': str(duration),
                'thumbnail': thumb_url,
                'channel': str(channel_name),
                'link': f"https://www.youtube.com/watch?v={vid}",
            })
    except Exception as e:
        print(f"[VIDEOSSEARCH FALLBACK -> yt-dlp for '{query}']: {e}")

    if normalized:
        return normalized

    # Fallback: yt-dlp flat search (resilient against YouTube API/httpx changes)
    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': 'in_playlist',
            'skip_download': True,
            'noplaylist': True,
            'socket_timeout': 15,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False) or {}
            for entry in (info.get('entries') or []):
                if not isinstance(entry, dict):
                    continue
                vid = entry.get('id')
                if not vid:
                    continue
                title = entry.get('title') or 'Unknown Title'
                dur_secs = entry.get('duration')
                duration_str = (
                    _format_seconds_short(dur_secs)
                    if isinstance(dur_secs, (int, float))
                    else (entry.get('duration_string') or 'Unknown')
                )
                thumb_url = entry.get('thumbnail') or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
                channel_name = entry.get('channel') or entry.get('uploader') or 'YouTube'
                normalized.append({
                    'id': str(vid),
                    'title': str(title),
                    'duration': str(duration_str),
                    'thumbnail': thumb_url,
                    'channel': str(channel_name),
                    'link': f"https://www.youtube.com/watch?v={vid}",
                })
    except Exception as e:
        print(f"[YT-DLP SEARCH ERROR for '{query}']: {e}")

    return normalized


_RECOMMENDED_FALLBACK_CACHE = {'timestamp': 0.0, 'items': []}
_DISCOVERY_CACHE = {'timestamp': 0.0, 'items': []}
_HOME_FEED_TTL = 3600  # 1 hour cache to prevent YouTube rate-limiting on page reloads

def add_to_search_history(request, query):
    """Add search query to user's session-based search history"""
    if not query or len(query.strip()) < 2:
        return
    
    # Get existing search history from session
    search_history = request.session.get('search_history', [])
    
    # Clean and normalize the query
    clean_query = query.strip().lower()
    
    # Remove if already exists (to move it to front)
    search_history = [q for q in search_history if q.lower() != clean_query]
    
    # Add to front of list
    search_history.insert(0, query.strip())
    
    # Keep only last 20 searches
    search_history = search_history[:20]
    
    # Save back to session
    request.session['search_history'] = search_history
    request.session.modified = True

def extract_artists_from_history(search_history):
    """Extract potential artist names from search history"""
    artists = []
    common_music_words = ['official', 'music', 'video', 'mv', 'audio', 'song', 'lyrics', 'live', 'cover', 'remix']
    
    for query in search_history:
        # Split query and filter out common music words
        words = query.lower().split()
        potential_artists = [word for word in words if word not in common_music_words and len(word) > 2]
        
        # Take first 2-3 words as potential artist names
        artists.extend(potential_artists[:3])
    
    return artists

def get_personalized_recommendations(request):
    """Generate recommendations based on user's search history"""
    search_history = request.session.get('search_history', [])
    
    if not search_history:
        return []
    
    recommendations = []
    
    try:
        # Extract artists/keywords from search history
        artists = extract_artists_from_history(search_history)
        
        # Count frequency of artists/keywords
        artist_counts = Counter(artists)
        top_artists = [artist for artist, count in artist_counts.most_common(5)]
        
        # Generate recommendation queries based on search patterns
        recommendation_queries = []
        
        # Use recent searches directly
        for query in search_history[:3]:
            recommendation_queries.append(f"{query} similar artists")
            recommendation_queries.append(f"{query} related songs")
        
        # Use top artists
        for artist in top_artists[:3]:
            recommendation_queries.append(f"{artist} popular songs")
            recommendation_queries.append(f"{artist} latest music")
        
        # Search for recommendations
        for query in recommendation_queries[:6]:  # Limit queries to avoid too many API calls
            try:
                results_data = search_youtube_videos(query, limit=5)
                
                for video in results_data:
                    if len(recommendations) >= 15:  # Limit total recommendations
                        break
                        
                    video_id = video['id']
                    title = video['title']
                    link = video['link']
                    thumbnail = video['thumbnail']
                    duration = video['duration']
                    
                    if (not is_kids_content(title) and
                        not is_movie_content(title) and
                        not is_live_content(title) and
                        not any(keyword in title.lower() for keyword in ['album', 'discography', 'playlist'])):
                        if not any(rec['video_id'] == video_id for rec in recommendations):
                            recommendations.append({
                                'title': title,
                                'url': link,
                                'video_id': video_id,
                                'thumbnail': thumbnail,
                                'duration': duration,
                                'source': 'personalized'
                            })
                
                if len(recommendations) >= 12:
                    break
                    
            except Exception as e:
                print(f"[PERSONALIZED RECOMMENDATION ERROR]: {e}")
                continue
                
    except Exception as e:
        print(f"[PERSONALIZED RECOMMENDATIONS ERROR]: {e}")
    
    return recommendations

def get_recommended_songs(request=None):
    """Fetch trending Filipino songs + personalized recommendations based on search history"""
    recommended = []
    
    # First, get personalized recommendations if user has search history
    if request:
        search_history = request.session.get('search_history', [])
        if search_history:
            try:
                # Extract artists/keywords from search history
                artists = extract_artists_from_history(search_history)
                
                # Count frequency of artists/keywords
                artist_counts = Counter(artists)
                top_artists = [artist for artist, count in artist_counts.most_common(3)]
                
                # Generate recommendation queries based on search patterns
                recommendation_queries = []
                
                # Use recent searches directly
                for query in search_history[:2]:
                    recommendation_queries.append(f"{query} popular songs")
                    recommendation_queries.append(f"{query} similar artists")
                
                # Use top artists
                for artist in top_artists[:2]:
                    recommendation_queries.append(f"{artist} best songs")
                
                # Search for personalized recommendations
                for query in recommendation_queries[:4]:  # Limit to avoid too many API calls
                    try:
                        results_data = search_youtube_videos(query, limit=3)
                        
                        for video in results_data:
                            if len(recommended) >= 6:  # Reserve space for Filipino songs
                                break
                                
                            video_id = video['id']
                            title = video['title']
                            link = video['link']
                            thumbnail = video['thumbnail']
                            duration = video['duration']
                            
                            if (not is_kids_content(title) and
                                not is_movie_content(title) and
                                not is_live_content(title) and
                                not any(keyword in title.lower() for keyword in ['album', 'discography', 'playlist'])):
                                if not any(rec['video_id'] == video_id for rec in recommended):
                                    recommended.append({
                                        'title': title,
                                        'url': link,
                                        'video_id': video_id,
                                        'thumbnail': thumbnail,
                                        'duration': duration,
                                        'source': 'personalized'
                                    })
                        
                        if len(recommended) >= 6:
                            break
                            
                    except Exception as e:
                        print(f"[PERSONALIZED RECOMMENDATION ERROR]: {e}")
                        continue
                        
            except Exception as e:
                print(f"[SEARCH HISTORY ERROR]: {e}")
    
    # Then, add Filipino trending songs to fill the rest
    try:
        # Only use fallback songs if no personalized recommendations exist
        if len(recommended) == 0:
            now = time.time()
            if _RECOMMENDED_FALLBACK_CACHE['items'] and (now - _RECOMMENDED_FALLBACK_CACHE['timestamp']) < _HOME_FEED_TTL:
                return list(_RECOMMENDED_FALLBACK_CACHE['items'])[:12]

            # 🎆 Trending OPM & P-Pop for the New Year
            ph_fallback = list(pools.PH_FALLBACK_QUERIES)

            # 🥂 Global celebration & fresh-start hits
            global_fallback = list(pools.GLOBAL_FALLBACK_QUERIES)
            
            fallback_songs = ph_fallback + global_fallback
            
            for song in fallback_songs:
                if len(recommended) >= 12:
                    break
                try:
                    results_data = search_youtube_videos(song, limit=1)
                    if results_data:
                        video = results_data[0]
                        video_id = video['id']
                        title = video['title']
                        link = video['link']
                        thumbnail = video['thumbnail']
                        duration = video['duration']
                        
                        if (not is_kids_content(title) and
                            not is_movie_content(title) and
                            not is_live_content(title) and
                            not any(keyword in title.lower() for keyword in ['album', 'discography', 'playlist']) and
                            not any(rec['video_id'] == video_id for rec in recommended)):
                            source_tag = 'filipino_fallback' if song in ph_fallback else 'global_fallback'
                            recommended.append({
                                'title': title,
                                'url': link,
                                'video_id': video_id,
                                'thumbnail': thumbnail,
                                'duration': duration,
                                'source': source_tag
                            })
                except Exception:
                    continue

            if recommended:
                _RECOMMENDED_FALLBACK_CACHE['items'] = list(recommended)
                _RECOMMENDED_FALLBACK_CACHE['timestamp'] = now
                    
    except Exception as e:
        print(f"[RECOMMENDED SONGS ERROR]: {e}")
    
    return recommended[:12]  # Return max 12 recommendations

def get_discovery_recommendations():
    """Curated New Year 2027 global + Pinoy music discovery rails (cached)."""
    discovery_songs = []

    pinoy_pool = list(pools.DISCOVERY_PINOY)

    global_pool = list(pools.DISCOVERY_GLOBAL)

    now = time.time()
    if _DISCOVERY_CACHE['items'] and (now - _DISCOVERY_CACHE['timestamp']) < _HOME_FEED_TTL:
        return list(_DISCOVERY_CACHE['items'])

    try:
        selected_filipino = random.sample(pinoy_pool, min(3, len(pinoy_pool)))
        selected_global = random.sample(global_pool, min(3, len(global_pool)))
        all_selected_entries = selected_filipino + selected_global

        for entry in all_selected_entries:
            if len(discovery_songs) >= 12:
                break

            try:
                results_data = search_youtube_videos(entry["query"], limit=2)

                for video in results_data:
                    if len(discovery_songs) >= 12:
                        break

                    video_id = video['id']
                    title = video['title']
                    link = video['link']
                    thumbnail = video['thumbnail']
                    duration = video['duration']

                    if (not is_kids_content(title) and
                        not is_movie_content(title) and
                        not is_live_content(title) and
                        not any(keyword in title.lower() for keyword in ['album', 'discography', 'playlist']) and
                        not any(rec['video_id'] == video_id for rec in discovery_songs)):
                        artist_type = 'filipino' if entry in selected_filipino else 'global'
                        discovery_songs.append({
                            'title': title,
                            'url': link,
                            'video_id': video_id,
                            'thumbnail': thumbnail,
                            'duration': duration,
                            'artist': entry.get("label", entry["artist"]),
                            'artist_type': artist_type,
                            'source': 'discovery'
                        })

            except Exception as e:
                print(f"[DISCOVERY RECOMMENDATION ERROR for {entry['artist']}]: {e}")
                continue

        if discovery_songs:
            _DISCOVERY_CACHE['items'] = list(discovery_songs)
            _DISCOVERY_CACHE['timestamp'] = now

    except Exception as e:
        print(f"[DISCOVERY RECOMMENDATIONS ERROR]: {e}")

    return discovery_songs

def format_duration_label(seconds: float | None) -> str:
    if not seconds or seconds <= 0:
        return "Unknown"
    total_seconds = int(round(seconds))
    minutes, secs = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:d}:{secs:02d}"

def derive_metadata_from_filename(filename: str) -> tuple[str, str]:
    base = os.path.splitext(os.path.basename(filename))[0]
    base = re.sub(r'[_]+', ' ', base)
    base = re.sub(r'\s+', ' ', base).strip()
    if ' - ' in base:
        artist, title = base.split(' - ', 1)
    else:
        artist, title = "", base
    artist = artist.strip()
    title = title.strip()
    return (title or "Unknown Title", artist or "Unknown Artist")

def probe_audio_duration(path: str) -> float | None:
    try:
        result = subprocess.run(
            [
                'ffprobe',
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                path
            ],
            capture_output=True,
            text=True,
            check=True
        )
        duration = result.stdout.strip()
        return float(duration) if duration else None
    except Exception:
        return None

def redirect_to_loading(request):
    return redirect('converter:loading')

def loading_screen(request):
    return render(request, 'converter/loading.html')

def home(request):
    query = request.GET.get('query', '').strip()
    results = []
    recommended_songs = []
    discovery_recommendations = []
    filipino_discovery = []
    global_discovery = []
    search_error = ''

    if query:
        try:
            refined_query = f"{query} official music"
            results_data = search_youtube_videos(refined_query, limit=25)

            for video in results_data:
                title = video['title']
                if not is_kids_content(title) and not is_movie_content(title) and not is_live_content(title):
                    results.append({
                        'video_id': video['id'],
                        'title': title,
                        'link': video['link'],
                        'thumbnail': video['thumbnail'],
                        'duration': video['duration'],
                    })
                if len(results) >= 10:
                    break

            # If filters removed everything on refined query, retry with exact user query
            if not results:
                raw_results = search_youtube_videos(query, limit=15)
                for video in raw_results:
                    results.append({
                        'video_id': video['id'],
                        'title': video['title'],
                        'link': video['link'],
                        'thumbnail': video['thumbnail'],
                        'duration': video['duration'],
                    })
                    if len(results) >= 10:
                        break

            # Add query to search history
            add_to_search_history(request, query)
        except Exception as e:
            import traceback
            print(f"[SEARCH ERROR]: {e}")
            traceback.print_exc()
            search_error = "⚠️ Hindi makakonekta sa YouTube search ngayon. Pakisubukan muli maya-maya."

        # Reuse cached discovery instantly while searching so search stays fast
        if _DISCOVERY_CACHE['items']:
            discovery_recommendations = list(_DISCOVERY_CACHE['items'])
    
    else:
        # Show recommended songs when no search query
        recommended_songs = get_recommended_songs(request)
        discovery_recommendations = get_discovery_recommendations()

    if discovery_recommendations:
        filipino_discovery = [song for song in discovery_recommendations if song.get('artist_type') == 'filipino']
        global_discovery = [song for song in discovery_recommendations if song.get('artist_type') == 'global']

    return render(request, 'converter/home.html', {
        'results': results,
        'recommended_songs': recommended_songs,
        'discovery_recommendations': discovery_recommendations,
        'filipino_discovery': filipino_discovery,
        'global_discovery': global_discovery,
        'query': query,
        'search_error': search_error,
    })

def result(request):
    return render(request, 'converter/result.html')


def serve_converted_file(request, filename):
    """Serve a converted MP3/audio file from media/converted/ — works in dev and production."""
    import mimetypes
    from django.http import Http404

    safe_name = os.path.basename(filename or "")
    if not safe_name or safe_name != filename or safe_name.startswith("."):
        raise Http404("Invalid file name.")

    base_dir = os.path.realpath(os.path.join(settings.MEDIA_ROOT, 'converted'))
    file_path = os.path.realpath(os.path.join(base_dir, safe_name))
    if not file_path.startswith(base_dir + os.sep) or not os.path.isfile(file_path):
        raise Http404("File not found — it may have expired. Please convert again.")

    mime_type, _ = mimetypes.guess_type(file_path)
    return FileResponse(
        open(file_path, 'rb'),
        content_type=mime_type or 'application/octet-stream',
        as_attachment=True,
        filename=safe_name,
    )

def _result_error(request, title, error):
    """Render the shared result page in its error state (never raises)."""
    return render(request, "converter/result.html", {
        "title": title,
        "download_url": "",
        "thumbnail": "",
        "duration": "",
        "success": False,
        "error": error,
    })


def process(request):
    if request.method != "POST":
        return redirect("converter:home")

    video_id = (request.POST.get("video_id") or "").strip()
    if not YOUTUBE_ID_RE.match(video_id):
        return _result_error(request, "Invalid Video",
                             "❌ Invalid video selected. Please search again and choose a track.")

    url = f"https://{RAPIDAPI_HOST}/dl"
    headers = {"x-rapidapi-key": RAPIDAPI_KEY, "x-rapidapi-host": RAPIDAPI_HOST}

    try:
        # Extended timeout for slow internet connections
        r = requests.get(url, headers=headers, params={"id": video_id}, timeout=60)
        data = r.json()
        if not isinstance(data, dict):
            raise ValueError("Unexpected converter response")
    except requests.exceptions.Timeout:
        print(f"[TIMEOUT ERROR]: Request timed out for video_id: {video_id}")
        return _result_error(request, "Connection Timeout",
                             "⏱️ Connection timeout. Your internet might be slow. Please try again.")
    except requests.exceptions.ConnectionError:
        print(f"[CONNECTION ERROR]: Network connection failed for video_id: {video_id}")
        return _result_error(request, "Connection Failed",
                             "🌐 Network connection failed. Check your internet and try again.")
    except Exception as e:
        print(f"[RapidAPI ERROR]: {e}")
        return _result_error(request, "Download Failed", "⚠️ API error. Please try again later.")

    link = data.get("link")
    if isinstance(link, str) and link.startswith(("https://", "http://")):
        return render(request, "converter/result.html", {
            "title": str(data.get("title") or "Unknown"),
            "download_url": link,
            "thumbnail": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            "duration": str(data.get("duration") or ""),
            "success": True,
        })

    return _result_error(request, "Download Failed",
                         "❌ Conversion failed. This video may be unavailable. Please try another one.")


def search_suggestions(request):
    """API endpoint for search suggestions"""
    query = request.GET.get('q', '').strip()
    
    if not query or len(query) < 2:
        return JsonResponse({'suggestions': []})
    
    try:
        # Get search suggestions from YouTube (with yt-dlp fallback)
        results_data = search_youtube_videos(query, limit=8)
        
        suggestions = []
        for video in results_data:
            title = video['title']
            
            if (not is_kids_content(title) and
                not is_movie_content(title) and
                not is_live_content(title)):
                
                clean_title = re.sub(r'\s*\(.*?\)\s*', '', title)
                clean_title = re.sub(r'\s*\[.*?\]\s*', '', clean_title)
                clean_title = re.sub(r'\s*(official|music|video|mv|audio|song)\s*', '', clean_title, flags=re.IGNORECASE)
                clean_title = clean_title.strip() or title
                
                suggestions.append({
                    'title': clean_title,
                    'original_title': title,
                    'video_id': video['id'],
                    'thumbnail': video['thumbnail']
                })
                
                if len(suggestions) >= 6:
                    break
        
        return JsonResponse({'suggestions': suggestions})
        
    except Exception as e:
        print(f"[SEARCH SUGGESTIONS ERROR]: {e}")
        return JsonResponse({'suggestions': []})


# ── 🎧 "Made For You" FYP shelf (Spotify-style) ──────────
_FYP_CACHE = {'timestamp': 0.0, 'items': []}
_FYP_TTL = 3600  # 1 hour: repeat visits are instant and YouTube is not hammered
_FYP_MOOD_ORDER = ('party', 'pinoy', 'fresh', 'hugot')


def _fyp_item(video, seed=None, **overrides):
    """Normalise one search result into the JSON shape consumed by the FYP shelf."""
    vid = video['id']
    seed = seed or {}
    item = {
        'video_id': vid,
        'title': video['title'],
        'artist': seed.get('artist') or video.get('channel') or 'YouTube',
        'channel': video.get('channel') or seed.get('artist') or 'YouTube',
        'duration': video.get('duration') if video.get('duration') not in (None, '', 'Unknown') else '3:30',
        'thumbnail': f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        'preview_url': f"https://i.ytimg.com/an_webp/{vid}/mqdefault_6s.webp",
        'mood': seed.get('mood', 'foryou'),
        'mood_label': pools.FYP_MOODS.get(seed.get('mood'), '🎯 Picked For You'),
        'mix_tag': seed.get('mix_tag', ''),
        'match_score': random.randint(93, 99),
    }
    item.update(overrides)
    return item


def _resolve_fyp_seed(seed):
    """Resolve one curated seed to a real, live YouTube video (None if unavailable)."""
    try:
        for video in search_youtube_videos(seed['query'], limit=3):
            title = video['title']
            if is_kids_content(title) or is_movie_content(title):
                continue
            return _fyp_item(video, seed)
    except Exception as e:
        print(f"[FYP SEED ERROR for {seed.get('artist')}]: {e}")
    return None


def _get_cached_fyp_base():
    """Curated FYP items, resolved with gentle concurrency and cached for an hour."""
    now = time.time()
    if _FYP_CACHE['items'] and (now - _FYP_CACHE['timestamp']) < _FYP_TTL:
        return list(_FYP_CACHE['items'])

    items, seen = [], set()
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(_resolve_fyp_seed, seed) for seed in pools.FYP_SEEDS]
        for future in as_completed(futures):
            try:
                item = future.result()
            except Exception:
                continue
            if item and item['video_id'] not in seen:
                seen.add(item['video_id'])
                items.append(item)

    if items:
        _FYP_CACHE['items'] = items
        _FYP_CACHE['timestamp'] = now
    return list(items)


def _get_personalized_fyp_picks(request, existing_ids):
    """Up to two 'Picked For You' items based on the visitor's recent searches."""
    picks = []
    for query in (request.session.get('search_history', []) or [])[:2]:
        try:
            for video in search_youtube_videos(f"{query} official music video", limit=3):
                title = video['title']
                if video['id'] in existing_ids:
                    continue
                if is_kids_content(title) or is_movie_content(title) or is_live_content(title):
                    continue
                existing_ids.add(video['id'])
                picks.append(_fyp_item(
                    video, None,
                    artist=video.get('channel') or 'For You',
                    mix_tag=f"Because you searched “{str(query)[:20]}”",
                    match_score=99,
                ))
                break
        except Exception:
            continue
    return picks


@require_GET
def fyp_api(request):
    """JSON feed for the 'Made For You' shelf. ?mood=party|pinoy|fresh|hugot  ?shuffle=1"""
    mood = request.GET.get('mood', 'all').strip().lower()
    do_shuffle = request.GET.get('shuffle') == '1'

    base_items = _get_cached_fyp_base()
    seen_ids = {item['video_id'] for item in base_items}
    personalized = _get_personalized_fyp_picks(request, seen_ids)

    buckets = {key: [] for key in _FYP_MOOD_ORDER}
    for item in base_items:
        if item['mood'] in buckets:
            buckets[item['mood']].append(item)
    if do_shuffle:
        for bucket in buckets.values():
            random.shuffle(bucket)

    interleaved = list(personalized)
    for idx in range(max((len(b) for b in buckets.values()), default=0)):
        for key in _FYP_MOOD_ORDER:
            if idx < len(buckets[key]):
                interleaved.append(buckets[key][idx])

    videos = interleaved if mood in ('', 'all') else [v for v in interleaved if v['mood'] == mood]
    return JsonResponse({
        'videos': videos,
        'total': len(videos),
        'has_personalized': bool(personalized),
    })


@require_GET
def robots_txt(request):
    site = getattr(settings, 'SITE_URL', '').rstrip('/')
    body = "\n".join([
        "User-agent: *",
        "Allow: /",
        "Allow: /home/",
        "Disallow: /admin/",
        "Disallow: /process/",
        "Disallow: /download/",
        "Disallow: /media/",
        "Disallow: /api/",
        "",
        f"Sitemap: {site}/sitemap.xml",
        "",
    ])
    return HttpResponse(body, content_type="text/plain; charset=utf-8")


@require_GET
def google_verification(request):
    """Google Search Console ownership verification (must stay at this exact URL)."""
    return HttpResponse(
        "google-site-verification: googlef7a4e737ec62d8fa.html",
        content_type="text/html; charset=utf-8",
    )


def process_video_to_mp3(video_path, output_path):
    """Convert video file to MP3 using FFmpeg"""
    try:
        # FFmpeg command to convert video to MP3
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vn',  # No video
            '-acodec', 'mp3',
            '-ab', '192k',  # Audio bitrate
            '-ar', '44100',  # Audio sample rate
            '-y',  # Overwrite output file
            output_path
        ]
        
        # Run FFmpeg
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            return True, "Conversion successful"
        else:
            return False, f"FFmpeg error: {result.stderr}"
            
    except FileNotFoundError:
        return False, "FFmpeg not found. Please install FFmpeg."
    except Exception as e:
        return False, f"Conversion error: {str(e)}"

def video_upload(request):
    """Handle video file upload and conversion to MP3"""
    if request.method == "POST":
        video_file = request.FILES.get('video_file')
        
        if not video_file:
            return render(request, "converter/result.html", {
                "title": "Upload Failed",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "❌ No video file uploaded. Please select a video file.",
            })
        
        # Check file size (100MB limit)
        max_size = 100 * 1024 * 1024  # 100MB
        if video_file.size > max_size:
            return render(request, "converter/result.html", {
                "title": "Upload Failed",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "📦 File too large. Maximum size is 100MB.",
            })
        
        # Check file extension
        allowed_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.3gp', '.webm']
        file_ext = os.path.splitext(video_file.name)[1].lower()
        if file_ext not in allowed_extensions:
            return render(request, "converter/result.html", {
                "title": "Upload Failed",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "🚫 Unsupported file format. Please use MP4, AVI, MOV, MKV, WMV, FLV, 3GP, or WEBM.",
            })
        
        try:
            # Generate unique filename
            unique_id = str(uuid.uuid4())
            original_name = os.path.splitext(video_file.name)[0]
            sanitized_name = sanitize_filename(original_name)
            
            # Create temporary directory for processing
            with tempfile.TemporaryDirectory() as temp_dir:
                # Save uploaded video
                video_filename = f"{unique_id}_input{file_ext}"
                video_path = os.path.join(temp_dir, video_filename)
                
                with open(video_path, 'wb+') as destination:
                    for chunk in video_file.chunks():
                        destination.write(chunk)
                
                # Convert to MP3
                mp3_filename = f"{sanitized_name}_{unique_id}.mp3"
                mp3_path = os.path.join(temp_dir, mp3_filename)
                
                success, message = process_video_to_mp3(video_path, mp3_path)
                
                if success and os.path.exists(mp3_path):
                    # Save MP3 to media directory
                    media_dir = os.path.join(settings.MEDIA_ROOT, 'converted')
                    os.makedirs(media_dir, exist_ok=True)
                    
                    final_mp3_path = os.path.join(media_dir, mp3_filename)
                    
                    # Copy converted file to media directory
                    import shutil
                    shutil.copy2(mp3_path, final_mp3_path)
                    
                    # Generate download URL using the dedicated serve view (works in dev + production)
                    download_url = f"/download/{mp3_filename}"
                    
                    return render(request, "converter/result.html", {
                        "title": f"{sanitized_name}",
                        "download_url": download_url,
                        "thumbnail": "https://i.imgur.com/8pTSvjV.png",  # Generic music icon
                        "duration": "Unknown",
                        "success": True,
                        "is_video_conversion": True,
                    })
                else:
                    return render(request, "converter/result.html", {
                        "title": "Conversion Failed",
                        "download_url": "",
                        "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                        "duration": "",
                        "success": False,
                        "error": f"⚠️ {message}",
                    })
                    
        except Exception as e:
            print(f"[VIDEO UPLOAD ERROR]: {e}")
            return render(request, "converter/result.html", {
                "title": "Upload Failed",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "🔧 Upload processing failed. Please try again.",
            })
    
    return redirect("converter:home")


# 🎬 NEW FEATURE: Music to Video
def music_to_video(request):
    """Upload audio file → Extract metadata → Search for official music video → Download"""
    if request.method == "POST":
        audio_file = request.FILES.get('audio_file')
        
        if not audio_file:
            return render(request, "converter/musicvideo_result.html", {
                "error": "No audio file uploaded",
                "detected_title": "",
                "detected_artist": "",
                "detected_duration": "Unknown",
            })
        
        try:
            # Import audio metadata library
            try:
                from mutagen import File as MutagenFile
            except ImportError:
                return render(request, "converter/musicvideo_result.html", {
                    "error": "Music metadata library not installed. Please install 'mutagen'.",
                    "detected_title": "",
                    "detected_artist": "",
                })
            
            # Save temp file
            temp_dir = tempfile.mkdtemp()
            temp_path = os.path.join(temp_dir, audio_file.name)
            
            with open(temp_path, 'wb') as f:
                for chunk in audio_file.chunks():
                    f.write(chunk)
            
            # Extract metadata
            audio_metadata = MutagenFile(temp_path, easy=True)
            title = audio_metadata.get('title', [''])[0] if audio_metadata else ''
            artist = audio_metadata.get('artist', [''])[0] if audio_metadata else ''
            duration_seconds = None

            if not title or title.lower() in ['unknown', '']:
                title, fallback_artist = derive_metadata_from_filename(audio_file.name)
                if not artist or artist.lower() in ['unknown', '']:
                    artist = fallback_artist

            if not artist or artist.lower() in ['unknown', '']:
                artist = "Unknown Artist"

            duration_seconds = probe_audio_duration(temp_path)
            duration_label = format_duration_label(duration_seconds)
            
            # Clean up temp file
            import shutil
            shutil.rmtree(temp_dir)
            
            # Search YouTube for official video (with yt-dlp fallback)
            search_query = f"{artist} {title} official music video"
            results_data = search_youtube_videos(search_query, limit=5)
            
            if results_data:
                video = results_data[0]
                video_id = video['id']
                video_title = video['title']
                thumbnail = video['thumbnail']
                channel = video['channel']
                duration = video['duration']

                download_base = reverse('converter:music_video_download', args=[video_id])
                default_quality = f"{download_base}?quality=720p"
                
                return render(request, "converter/musicvideo_result.html", {
                    "detected_title": title,
                    "detected_artist": artist,
                    "detected_duration": duration_label,
                    "video_title": video_title,
                    "video_thumbnail": thumbnail,
                    "channel_name": channel,
                    "duration": duration,
                    "download_url": default_quality,
                    "download_url_720p": default_quality,
                    "download_url_1080p": f"{download_base}?quality=1080p",
                    "download_url_4k": f"{download_base}?quality=4k",
                    "video_id": video_id,
                    "success": True,
                })
            else:
                return render(request, "converter/musicvideo_result.html", {
                    "detected_title": title,
                    "detected_artist": artist,
                    "detected_duration": duration_label,
                    "error": "No official video found for this song",
                    "success": False,
                })
                
        except Exception as e:
            print(f"[MUSIC TO VIDEO ERROR]: {e}")
            return render(request, "converter/musicvideo_result.html", {
                "error": f"Error processing audio: {str(e)}",
                "detected_title": "",
                "detected_artist": "",
            })
    
    return redirect("converter:home")


def music_video_download(request, video_id):
    """Return a direct CDN link for the requested quality to avoid heavy downloads on the server."""
    if not YOUTUBE_ID_RE.match(video_id or ""):
        return render(request, "converter/musicvideo_result.html", {
            "error": "Invalid video link. Please search again.",
            "success": False,
        })
    quality = request.GET.get('quality', '720p').lower()
    # Progressive MP4 for <=720p and audio-only stream to minimize processing.
    format_map = {
        '720p': 'best[height<=720][ext=mp4]/best[ext=mp4]',
        'audio': 'bestaudio[ext=m4a]/bestaudio/best'
    }
    format_selector = format_map.get(quality, format_map['720p'])
    youtube_url = f"https://www.youtube.com/watch?v={video_id}"

    try:
        ydl_opts = {
            'format': format_selector,
            'quiet': True,
            'skip_download': True,
            'noplaylist': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(youtube_url, download=False)

        stream_url = info.get('url')
        if not stream_url:
            requested_formats = info.get('requested_formats') or info.get('formats') or []
            if requested_formats:
                stream_url = requested_formats[0].get('url')

        if not stream_url:
            raise ValueError("Unable to retrieve stream URL from YouTube.")

        return redirect(stream_url)

    except Exception as e:
        print(f"[MUSIC VIDEO DOWNLOAD ERROR]: {e}")
        return render(request, "converter/musicvideo_result.html", {
            "error": "Failed to open the direct video stream. Please try again or choose another quality.",
            "success": False,
        })


# 🎚️ NEW FEATURE: Bitrate Changer
def bitrate_changer(request):
    """Upload audio → Analyze current bitrate → Convert to target bitrate → Download"""
    if request.method == "POST":
        audio_file = request.FILES.get('bitrate_audio_file')
        target_bitrate = request.POST.get('target_bitrate')
        
        if not audio_file or not target_bitrate:
            return render(request, "converter/bitrate_result.html", {
                "error": "Missing audio file or target bitrate",
                "success": False,
            })

        file_ext_check = os.path.splitext(audio_file.name)[1].lower()
        if target_bitrate not in ALLOWED_BITRATES:
            return render(request, "converter/bitrate_result.html", {
                "error": "Invalid target quality selected.",
                "success": False,
            })
        if file_ext_check not in ALLOWED_AUDIO_EXTENSIONS:
            return render(request, "converter/bitrate_result.html", {
                "error": "Unsupported audio format. Use MP3, WAV, M4A, FLAC, OGG, or AAC.",
                "success": False,
            })
        if audio_file.size > MAX_AUDIO_UPLOAD_BYTES:
            return render(request, "converter/bitrate_result.html", {
                "error": "File too large. Maximum size is 50MB.",
                "success": False,
            })
        
        try:
            # Generate unique filename
            unique_id = str(uuid.uuid4())
            original_name = os.path.splitext(audio_file.name)[0]
            sanitized_name = sanitize_filename(original_name)
            file_ext = os.path.splitext(audio_file.name)[1].lower()
            
            with tempfile.TemporaryDirectory() as temp_dir:
                # Save uploaded audio
                input_path = os.path.join(temp_dir, f"input{file_ext}")
                
                with open(input_path, 'wb') as f:
                    for chunk in audio_file.chunks():
                        f.write(chunk)
                
                # Analyze current bitrate using FFprobe
                try:
                    probe_cmd = [
                        'ffprobe',
                        '-v', 'error',
                        '-show_entries', 'format=bit_rate',
                        '-of', 'default=noprint_wrappers=1:nokey=1',
                        input_path
                    ]
                    result = subprocess.run(probe_cmd, capture_output=True, text=True)
                    original_bitrate = int(result.stdout.strip()) // 1000  # Convert to kbps
                except:
                    original_bitrate = 192  # Default if detection fails
                
                # Determine output format and settings
                if target_bitrate == 'flac':
                    output_ext = '.flac'
                    output_path = os.path.join(temp_dir, f"{sanitized_name}{output_ext}")
                    ffmpeg_cmd = [
                        'ffmpeg', '-i', input_path,
                        '-c:a', 'flac',
                        '-y', output_path
                    ]
                else:
                    output_ext = '.mp3'
                    output_path = os.path.join(temp_dir, f"{sanitized_name}{output_ext}")
                    ffmpeg_cmd = [
                        'ffmpeg', '-i', input_path,
                        '-c:a', 'libmp3lame',
                        '-b:a', f"{target_bitrate}k",
                        '-y', output_path
                    ]
                
                # Run conversion
                result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
                
                if result.returncode == 0 and os.path.exists(output_path):
                    # Save converted file
                    media_dir = os.path.join(settings.MEDIA_ROOT, 'converted')
                    os.makedirs(media_dir, exist_ok=True)
                    
                    final_filename = f"{sanitized_name}_{unique_id}{output_ext}"
                    final_path = os.path.join(media_dir, final_filename)
                    
                    import shutil
                    shutil.copy2(output_path, final_path)
                    
                    # Calculate file sizes
                    original_size = round(audio_file.size / (1024 * 1024), 2)
                    new_size = round(os.path.getsize(final_path) / (1024 * 1024), 2)
                    
                    download_url = f"/download/{final_filename}"
                    
                    return render(request, "converter/bitrate_result.html", {
                        "original_filename": audio_file.name,
                        "original_bitrate": original_bitrate,
                        "target_bitrate": target_bitrate,
                        "original_size": original_size,
                        "new_size": new_size,
                        "quality_improved": (target_bitrate == 'flac' or int(target_bitrate) > original_bitrate),
                        "download_url": download_url,
                        "success": True,
                    })
                else:
                    return render(request, "converter/bitrate_result.html", {
                        "error": f"Conversion failed: {result.stderr}",
                        "success": False,
                    })
                    
        except Exception as e:
            print(f"[BITRATE CHANGER ERROR]: {e}")
            return render(request, "converter/bitrate_result.html", {
                "error": f"Error processing audio: {str(e)}",
                "success": False,
            })
    
    return redirect("converter:home")
