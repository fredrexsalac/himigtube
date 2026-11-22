from django.shortcuts import render, redirect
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
    component['link'] = 'https://www.youtube.com/watch?v=' + (component_id or '')
    component['channel']['link'] = 'https://www.youtube.com/channel/' + (channel_id or '')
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
    component['link'] = 'https://www.youtube.com/playlist?list=' + (playlist_id or '')
    component['channel']['link'] = 'https://www.youtube.com/channel/' + (channel_id or '')
    return component

ComponentHandler._getVideoComponent = patched_getVideoComponent
ComponentHandler._getPlaylistComponent = patched_getPlaylistComponent


# Your RapidAPI credentials
RAPIDAPI_KEY = "52e6b02768msh62880254bc3809fp1f4474jsn915acd488aaa"
RAPIDAPI_HOST = "youtube-mp36.p.rapidapi.com"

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

            # 🎄 Trending OPM & Pinoy Christmas 2026
            ph_fallback = [
                "Jose Mari Chan Christmas In Our Hearts official music video",
                "ABS-CBN Star Ng Pasko official music video",
                "Ben&Ben Bibingka official music video",
                "BINI Pantropiko official music video",
                "SB19 Gento official music video",
                "Cup of Joe Multo official music video",
            ]

            # ❄️ Global Christmas & Holiday Hits 2026
            global_fallback = [
                "Mariah Carey All I Want For Christmas Is You official music video",
                "Wham Last Christmas official music video",
                "Ariana Grande Santa Tell Me official music video",
                "Sia Snowman official music video",
                "Michael Buble It's Beginning To Look A Lot Like Christmas official audio",
                "Kelly Clarkson Underneath the Tree official audio",
                "Sabrina Carpenter A Nonsense Christmas official audio",
                "Laufey Winter Wonderland official audio",
                "Brenda Lee Rockin' Around The Christmas Tree official music video",
                "Bobby Helms Jingle Bell Rock official audio",
                "Pentatonix Hallelujah official music video",
                "Ed Sheeran Elton John Merry Christmas official music video",
            ]
            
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
    """Get curated Christmas 2026 global and Pinoy Pasko OPM music recommendations"""
    discovery_songs = []

    filipino_christmas_pool = [
        {
            "artist": "Jose Mari Chan",
            "label": "Jose Mari Chan 🎄 (King of Pinoy Christmas)",
            "query": "Jose Mari Chan Christmas In Our Hearts official music video"
        },
        {
            "artist": "Ben&Ben",
            "label": "Ben&Ben ❄️ (Simbang Gabi Anthem)",
            "query": "Ben&Ben Bibingka official music video"
        },
        {
            "artist": "ABS-CBN All-Stars",
            "label": "Star Ng Pasko ⭐ (Pinoy Christmas Classic)",
            "query": "ABS-CBN Bro Ikaw Ang Star Ng Pasko official music video"
        },
        {
            "artist": "BINI",
            "label": "BINI 🎁 (P-Pop Holiday Favorites)",
            "query": "BINI Salamin Salamin official music video"
        },
        {
            "artist": "SB19",
            "label": "SB19 ✨ (P-Pop Kings)",
            "query": "SB19 Mapa official music video"
        },
        {
            "artist": "Aegis",
            "label": "Aegis 🔔 (Pinoy Christmas Bonus)",
            "query": "Aegis Christmas Bonus official music video"
        },
        {
            "artist": "Cup of Joe",
            "label": "Cup of Joe 🎶 (OPM Cozy Nights)",
            "query": "Cup of Joe Tingin official music video"
        },
        {
            "artist": "Ariel Rivera",
            "label": "Ariel Rivera 🕯️ (Sana Ngayong Pasko)",
            "query": "Ariel Rivera Sana Ngayong Pasko official audio"
        },
    ]

    global_christmas_pool = [
        {
            "artist": "Mariah Carey",
            "label": "Mariah Carey 🎄 (Queen of Christmas)",
            "query": "Mariah Carey All I Want For Christmas Is You official music video"
        },
        {
            "artist": "Wham!",
            "label": "Wham! ❄️ (Timeless Holiday Classic)",
            "query": "Wham Last Christmas official music video"
        },
        {
            "artist": "Ariana Grande",
            "label": "Ariana Grande 🎀 (Holiday Pop Anthem)",
            "query": "Ariana Grande Santa Tell Me official music video"
        },
        {
            "artist": "Sia",
            "label": "Sia ⛄ (Cozy Winter Magic)",
            "query": "Sia Snowman official music video"
        },
        {
            "artist": "Michael Bublé",
            "label": "Michael Bublé 🎷 (Warm Christmas Jazz)",
            "query": "Michael Buble It's Beginning To Look A Lot Like Christmas official audio"
        },
        {
            "artist": "Kelly Clarkson",
            "label": "Kelly Clarkson 🎁 (Modern Holiday Hit)",
            "query": "Kelly Clarkson Underneath the Tree official audio"
        },
        {
            "artist": "Laufey",
            "label": "Laufey 🎻 (Winter Jazz 2026)",
            "query": "Laufey Winter Wonderland official audio"
        },
        {
            "artist": "Ed Sheeran & Elton John",
            "label": "Ed Sheeran & Elton John 🔔 (Festive Duet)",
            "query": "Ed Sheeran Elton John Merry Christmas official music video"
        },
        {
            "artist": "Brenda Lee",
            "label": "Brenda Lee ⭐ (Retro Christmas Gold)",
            "query": "Brenda Lee Rockin' Around The Christmas Tree official music video"
        },
        {
            "artist": "Pentatonix",
            "label": "Pentatonix 🎤 (A Cappella Holiday)",
            "query": "Pentatonix Mary Did You Know official music video"
        },
    ]

    now = time.time()
    if _DISCOVERY_CACHE['items'] and (now - _DISCOVERY_CACHE['timestamp']) < _HOME_FEED_TTL:
        return list(_DISCOVERY_CACHE['items'])

    try:
        selected_filipino = random.sample(filipino_christmas_pool, min(3, len(filipino_christmas_pool)))
        selected_global = random.sample(global_christmas_pool, min(3, len(global_christmas_pool)))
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
            search_error = "❄️ Hindi makakonekta sa YouTube search ngayon. Pakisubukan muli maya-maya."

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
    file_path = os.path.join(settings.MEDIA_ROOT, 'converted', filename)

    if not os.path.exists(file_path):
        from django.http import Http404
        raise Http404("File not found — it may have expired. Please convert again.")

    mime_type, _ = mimetypes.guess_type(file_path)
    mime_type = mime_type or 'application/octet-stream'

    response = FileResponse(
        open(file_path, 'rb'),
        content_type=mime_type,
        as_attachment=True,
        filename=filename,
    )
    return response

def process(request):
    if request.method == "POST":
        video_id = request.POST.get("video_id")

        if not video_id:
            return redirect("converter:home")

        # Call RapidAPI to convert with extended timeout for slow internet
        url = f"https://{RAPIDAPI_HOST}/dl"
        querystring = {"id": video_id}
        headers = {
            "x-rapidapi-key": RAPIDAPI_KEY,
            "x-rapidapi-host": RAPIDAPI_HOST
        }

        try:
            # Extended timeout for slow internet connections (60 seconds)
            r = requests.get(url, headers=headers, params=querystring, timeout=60)
            data = r.json()

            if "link" in data and data["link"]:
                return render(request, "converter/result.html", {
                    "title": data.get("title", "Unknown"),
                    "download_url": data["link"],
                    "thumbnail": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
                    "duration": data.get("duration", ""),
                    "success": True,
                })
            else:
                return render(request, "converter/result.html", {
                    "title": "Download Failed",
                    "download_url": "",
                    "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                    "duration": "",
                    "success": False,
                    "error": "❌ Conversion failed. Please try again.",
                })

        except requests.exceptions.Timeout:
            print(f"[TIMEOUT ERROR]: Request timed out for video_id: {video_id}")
            return render(request, "converter/result.html", {
                "title": "Connection Timeout",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "⏱️ Connection timeout. Your internet might be slow. Please try again.",
            })
        except requests.exceptions.ConnectionError:
            print(f"[CONNECTION ERROR]: Network connection failed for video_id: {video_id}")
            return render(request, "converter/result.html", {
                "title": "Connection Failed",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "🌐 Network connection failed. Check your internet and try again.",
            })
        except Exception as e:
            print(f"[RapidAPI ERROR]: {e}")
            return render(request, "converter/result.html", {
                "title": "Download Failed",
                "download_url": "",
                "thumbnail": "https://media.tenor.com/IHdlTRsmcS4AAAAC/sad-cat.gif",
                "duration": "",
                "success": False,
                "error": "⚠️ API error. Please try again later.",
            })

    return redirect("converter:home")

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


# ── 🎄 Christmas FYP Videos 2026 (Spotify-style Made For You Feed) ──
_CHRISTMAS_FYP_CACHE = {
    'timestamp': 0.0,
    'items': [],
}
_CHRISTMAS_FYP_TTL = 3600  # 1 hour cache for instant repeat loads

CHRISTMAS_FYP_SEEDS = [
    # Pinoy Pasko
    {
        'mood': 'pinoy',
        'mood_label': '🇵🇭 Pinoy Pasko',
        'mix_tag': 'Pinoy Christmas Mix 2026',
        'artist': 'Jose Mari Chan',
        'query': 'Jose Mari Chan Christmas In Our Hearts official',
        'fallback_id': '',
        'fallback_title': 'Christmas In Our Hearts — Jose Mari Chan',
        'fallback_duration': '3:20',
    },
    {
        'mood': 'pinoy',
        'mood_label': '🇵🇭 Pinoy Pasko',
        'mix_tag': 'Simbang Gabi Acoustic',
        'artist': 'Ben&Ben',
        'query': 'Ben&Ben Bibingka official music video',
        'fallback_id': '',
        'fallback_title': 'Bibingka — Ben&Ben',
        'fallback_duration': '4:50',
    },
    {
        'mood': 'pinoy',
        'mood_label': '🇵🇭 Pinoy Pasko',
        'mix_tag': 'Pasko Classic Station ID',
        'artist': 'ABS-CBN All-Stars',
        'query': 'ABS-CBN Bro Ikaw Ang Star Ng Pasko official music video',
        'fallback_id': '',
        'fallback_title': 'Bro, Ikaw Ang Star Ng Pasko',
        'fallback_duration': '5:10',
    },
    {
        'mood': 'pinoy',
        'mood_label': '🇵🇭 Pinoy Pasko',
        'mix_tag': 'Noche Buena Party',
        'artist': 'Aegis',
        'query': 'Aegis Christmas Bonus official music video',
        'fallback_id': '',
        'fallback_title': 'Christmas Bonus — Aegis',
        'fallback_duration': '3:45',
    },
    # Party & Holiday Pop
    {
        'mood': 'party',
        'mood_label': '🎉 Party & Pop',
        'mix_tag': 'Holiday Pop Mix 2026',
        'artist': 'Mariah Carey',
        'query': 'Mariah Carey All I Want For Christmas Is You official music video',
        'fallback_id': 'aAkMkVFwAoo',
        'fallback_title': 'All I Want For Christmas Is You — Mariah Carey',
        'fallback_duration': '4:02',
    },
    {
        'mood': 'party',
        'mood_label': '🎉 Party & Pop',
        'mix_tag': 'Christmas Pop Radio',
        'artist': 'Ariana Grande',
        'query': 'Ariana Grande Santa Tell Me official music video',
        'fallback_id': 'nlR0MkrRklg',
        'fallback_title': 'Santa Tell Me — Ariana Grande',
        'fallback_duration': '3:24',
    },
    {
        'mood': 'party',
        'mood_label': '🎉 Party & Pop',
        'mix_tag': '80s Holiday Anthems',
        'artist': 'Wham!',
        'query': 'Wham Last Christmas official music video',
        'fallback_id': 'E8gmARGvPlI',
        'fallback_title': 'Last Christmas — Wham!',
        'fallback_duration': '4:38',
    },
    {
        'mood': 'party',
        'mood_label': '🎉 Party & Pop',
        'mix_tag': 'Upbeat Holiday Hits',
        'artist': 'Kelly Clarkson',
        'query': 'Kelly Clarkson Underneath the Tree official music video',
        'fallback_id': 'YfF10ow4YEo',
        'fallback_title': 'Underneath the Tree — Kelly Clarkson',
        'fallback_duration': '3:49',
    },
    # Cozy Winter & Acoustic
    {
        'mood': 'cozy',
        'mood_label': '☕ Cozy Winter',
        'mix_tag': 'Cozy Snowfall Chill',
        'artist': 'Sia',
        'query': 'Sia Snowman official music video',
        'fallback_id': 'gset79KMmt0',
        'fallback_title': 'Snowman — Sia',
        'fallback_duration': '2:45',
    },
    {
        'mood': 'cozy',
        'mood_label': '☕ Cozy Winter',
        'mix_tag': 'Fireplace Jazz Mix',
        'artist': 'Michael Bublé',
        'query': "Michael Buble It's Beginning To Look A Lot Like Christmas official audio",
        'fallback_id': 'QJ5DOWPGxwg',
        'fallback_title': "It's Beginning To Look A Lot Like Christmas — Michael Bublé",
        'fallback_duration': '3:27',
    },
    {
        'mood': 'cozy',
        'mood_label': '☕ Cozy Winter',
        'mix_tag': 'Winter Jazz 2026',
        'artist': 'Laufey',
        'query': 'Laufey Winter Wonderland official audio',
        'fallback_id': '',
        'fallback_title': 'Winter Wonderland — Laufey',
        'fallback_duration': '2:12',
    },
    {
        'mood': 'cozy',
        'mood_label': '☕ Cozy Winter',
        'mix_tag': 'Warm Holiday Duet',
        'artist': 'Ed Sheeran & Elton John',
        'query': 'Ed Sheeran Elton John Merry Christmas official music video',
        'fallback_id': '',
        'fallback_title': 'Merry Christmas — Ed Sheeran & Elton John',
        'fallback_duration': '3:32',
    },
    # Pasko Hugot
    {
        'mood': 'hugot',
        'mood_label': '💔 Pasko Hugot',
        'mix_tag': 'Malamig Ang Pasko Mix',
        'artist': 'Ariel Rivera',
        'query': 'Ariel Rivera Sana Ngayong Pasko official',
        'fallback_id': '',
        'fallback_title': 'Sana Ngayong Pasko — Ariel Rivera',
        'fallback_duration': '4:15',
    },
    {
        'mood': 'hugot',
        'mood_label': '💔 Pasko Hugot',
        'mix_tag': 'OPM Midnight Feels',
        'artist': 'Cup of Joe',
        'query': 'Cup of Joe Multo official music video',
        'fallback_id': '',
        'fallback_title': 'Multo — Cup of Joe',
        'fallback_duration': '4:05',
    },
    {
        'mood': 'hugot',
        'mood_label': '💔 Pasko Hugot',
        'mix_tag': 'OPM Holiday Hugot',
        'artist': 'Moira Dela Torre',
        'query': 'Moira Dela Torre Paubaya official music video',
        'fallback_id': '',
        'fallback_title': 'Paubaya — Moira Dela Torre',
        'fallback_duration': '4:42',
    },
    {
        'mood': 'hugot',
        'mood_label': '💔 Pasko Hugot',
        'mix_tag': 'OPM Late-Night Vibes',
        'artist': 'December Avenue',
        'query': 'December Avenue Sa Ngalan Ng Pag-Ibig official music video',
        'fallback_id': '',
        'fallback_title': 'Sa Ngalan Ng Pag-Ibig — December Avenue',
        'fallback_duration': '4:46',
    },
]


def _resolve_fyp_seed(seed):
    """Fetch a single real YouTube music video entry for the Christmas FYP feed."""
    try:
        results_data = search_youtube_videos(seed['query'], limit=3)
        for video in results_data:
            video_id = video['id']
            title = video['title']
            if is_kids_content(title) or is_movie_content(title):
                continue
            thumbnail = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
            duration = video['duration'] if video['duration'] != 'Unknown' else seed.get('fallback_duration', '3:30')
            channel = video['channel'] or seed['artist']
            return {
                'video_id': video_id,
                'title': title,
                'artist': seed['artist'],
                'channel': channel,
                'duration': duration,
                'thumbnail': thumbnail,
                'preview_url': f"https://i.ytimg.com/an_webp/{video_id}/mqdefault_6s.webp",
                'mood': seed['mood'],
                'mood_label': seed['mood_label'],
                'mix_tag': seed['mix_tag'],
                'match_score': random.randint(93, 99),
            }
    except Exception as e:
        print(f"[CHRISTMAS FYP SEED ERROR for {seed['artist']}]: {e}")

    # Clean fallback only when a verified fallback video_id is present
    fb_id = seed.get('fallback_id')
    if fb_id:
        return {
            'video_id': fb_id,
            'title': seed['fallback_title'],
            'artist': seed['artist'],
            'channel': seed['artist'],
            'duration': seed.get('fallback_duration', '3:30'),
            'thumbnail': f"https://i.ytimg.com/vi/{fb_id}/hqdefault.jpg",
            'preview_url': f"https://i.ytimg.com/an_webp/{fb_id}/mqdefault_6s.webp",
            'mood': seed['mood'],
            'mood_label': seed['mood_label'],
            'mix_tag': seed['mix_tag'],
            'match_score': random.randint(93, 99),
        }
    return None


def _get_cached_christmas_fyp_base():
    """Return cached base Christmas 2026 FYP videos (resolved with gentle concurrency)."""
    now = time.time()
    if _CHRISTMAS_FYP_CACHE['items'] and (now - _CHRISTMAS_FYP_CACHE['timestamp']) < _CHRISTMAS_FYP_TTL:
        return list(_CHRISTMAS_FYP_CACHE['items'])

    items = []
    seen_ids = set()
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(_resolve_fyp_seed, seed) for seed in CHRISTMAS_FYP_SEEDS]
        for future in as_completed(futures):
            try:
                item = future.result()
                if item and item['video_id'] not in seen_ids:
                    seen_ids.add(item['video_id'])
                    items.append(item)
            except Exception:
                continue

    if items:
        _CHRISTMAS_FYP_CACHE['items'] = items
        _CHRISTMAS_FYP_CACHE['timestamp'] = now
    return list(items)


def _get_personalized_fyp_picks(request, existing_ids):
    """Add up to 2 personalized FYP picks based on user's recent search history."""
    search_history = request.session.get('search_history', [])
    if not search_history:
        return []

    picks = []
    for query in search_history[:2]:
        try:
            for video in search_youtube_videos(f"{query} official music video", limit=3):
                vid = video['id']
                title = video['title']
                if vid in existing_ids:
                    continue
                if is_kids_content(title) or is_movie_content(title) or is_live_content(title):
                    continue
                existing_ids.add(vid)
                channel = video['channel'] or 'For You'
                picks.append({
                    'video_id': vid,
                    'title': title,
                    'artist': channel,
                    'channel': channel,
                    'duration': video['duration'] if video['duration'] != 'Unknown' else '3:30',
                    'thumbnail': f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                    'preview_url': f"https://i.ytimg.com/an_webp/{vid}/mqdefault_6s.webp",
                    'mood': 'foryou',
                    'mood_label': '🎯 Picked For You',
                    'mix_tag': f'Because you searched “{query[:20]}”',
                    'match_score': 99,
                })
                break
        except Exception:
            continue
    return picks


def christmas_fyp_api(request):
    """JSON endpoint powering the Spotify-style Christmas FYP Videos 2026 carousel."""
    mood = request.GET.get('mood', 'all').strip().lower()
    do_shuffle = request.GET.get('shuffle') == '1'

    base_items = _get_cached_christmas_fyp_base()
    seen_ids = {item['video_id'] for item in base_items}
    personalized = _get_personalized_fyp_picks(request, seen_ids)

    # Interleave moods smoothly for a balanced Spotify-style "All For You" discovery feed
    by_mood = {'pinoy': [], 'party': [], 'cozy': [], 'hugot': []}
    for item in base_items:
        bucket = by_mood.get(item['mood'])
        if bucket is not None:
            bucket.append(item)

    if do_shuffle:
        for bucket in by_mood.values():
            random.shuffle(bucket)

    interleaved = list(personalized)
    max_len = max((len(v) for v in by_mood.values()), default=0)
    for idx in range(max_len):
        for key in ('pinoy', 'party', 'cozy', 'hugot'):
            if idx < len(by_mood[key]):
                interleaved.append(by_mood[key][idx])

    if mood and mood != 'all':
        filtered = [item for item in interleaved if item['mood'] == mood]
    else:
        filtered = interleaved

    return JsonResponse({
        'videos': filtered,
        'total': len(filtered),
        'has_personalized': len(personalized) > 0,
    })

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
