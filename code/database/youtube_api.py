"""
YouTube API Integration Module
==============================

Handles all YouTube Data API v3 interactions for fetching
educational videos for grades 10-11.

Features:
- Search videos by grade, subject, chapter, lesson
- Fetch playlist information
- Get video statistics
- Manage trainers/channels

Author: Smart Education Team
"""

import requests
import json
import time
from datetime import datetime
from typing import Optional, List, Dict, Any

try:
    from .video_schema import (
        YOUTUBE_API_KEY,
        VALID_GRADES,
        SUBJECTS_BY_GRADE,
        VALID_LANGUAGES,
        VIDEO_PURPOSES
    )
except ImportError:
    from video_schema import (
        YOUTUBE_API_KEY,
        VALID_GRADES,
        SUBJECTS_BY_GRADE,
        VALID_LANGUAGES,
        VIDEO_PURPOSES
    )


class YouTubeAPIError(Exception):
    """Custom exception for YouTube API errors."""
    pass


class YouTubeAPI:
    """
    YouTube Data API v3 wrapper for educational video management.
    
    Usage:
        api = YouTubeAPI()
        videos = api.search_educational_videos('grade-10', 'mathematics')
    """
    
    BASE_URL = "https://www.googleapis.com/youtube/v3"
    
    def __init__(self, api_key: str = None):
        """
        Initialize YouTube API client.
        
        Args:
            api_key: YouTube API key (uses default if not provided)
        """
        self.api_key = api_key or YOUTUBE_API_KEY
        if not self.api_key:
            raise YouTubeAPIError("YouTube API key is required")
        
        self.session = requests.Session()
        self.last_request_time = 0
        self.min_request_interval = 0.1  # 100ms between requests
    
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict:
        """
        Make a request to YouTube API with rate limiting.
        
        Args:
            endpoint: API endpoint (e.g., 'search', 'videos')
            params: Request parameters
        
        Returns:
            dict: API response JSON
        
        Raises:
            YouTubeAPIError: If request fails
        """
        # Rate limiting
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            time.sleep(self.min_request_interval - elapsed)
        
        params['key'] = self.api_key
        url = f"{self.BASE_URL}/{endpoint}"
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            self.last_request_time = time.time()
            
            if response.status_code == 403:
                raise YouTubeAPIError("API quota exceeded or invalid API key")
            elif response.status_code == 400:
                raise YouTubeAPIError(f"Bad request: {response.text}")
            elif response.status_code != 200:
                raise YouTubeAPIError(f"API error {response.status_code}: {response.text}")
            
            return response.json()
            
        except requests.exceptions.Timeout:
            raise YouTubeAPIError("Request timeout")
        except requests.exceptions.RequestException as e:
            raise YouTubeAPIError(f"Request failed: {str(e)}")
    
    def search_videos(
        self,
        query: str,
        max_results: int = 50,
        order: str = "relevance",
        video_duration: str = None,
        page_token: str = None
    ) -> Dict:
        """
        Search for videos on YouTube.
        
        Args:
            query: Search query
            max_results: Maximum results (1-50)
            order: Ordering (relevance, date, rating, viewCount)
            video_duration: Filter by duration (short, medium, long)
            page_token: Page token for pagination
        
        Returns:
            dict: Search results with items and nextPageToken
        """
        params = {
            'part': 'snippet',
            'q': query,
            'type': 'video',
            'maxResults': max_results,
            'order': order,
        }
        
        if video_duration:
            params['videoDuration'] = video_duration
        
        if page_token:
            params['pageToken'] = page_token
        
        return self._make_request('search', params)
    
    def get_video_details(self, video_ids: List[str]) -> Dict:
        """
        Get detailed information about videos.
        
        Args:
            video_ids: List of YouTube video IDs (max 50)
        
        Returns:
            dict: Video details including statistics
        """
        if len(video_ids) > 50:
            raise YouTubeAPIError("Maximum 50 video IDs per request")
        
        params = {
            'part': 'snippet,contentDetails,statistics',
            'id': ','.join(video_ids)
        }
        
        return self._make_request('videos', params)
    
    def get_playlist_details(self, playlist_id: str) -> Dict:
        """
        Get playlist information.
        
        Args:
            playlist_id: YouTube playlist ID
        
        Returns:
            dict: Playlist details
        """
        params = {
            'part': 'snippet,contentDetails',
            'id': playlist_id
        }
        
        return self._make_request('playlists', params)
    
    def get_playlist_items(
        self,
        playlist_id: str,
        max_results: int = 50,
        page_token: str = None
    ) -> Dict:
        """
        Get videos in a playlist.
        
        Args:
            playlist_id: YouTube playlist ID
            max_results: Maximum results (1-50)
            page_token: Page token for pagination
        
        Returns:
            dict: Playlist items
        """
        params = {
            'part': 'snippet,contentDetails',
            'playlistId': playlist_id,
            'maxResults': max_results
        }
        
        if page_token:
            params['pageToken'] = page_token
        
        return self._make_request('playlistItems', params)
    
    def get_channel_details(self, channel_ids: List[str]) -> Dict:
        """
        Get channel information.
        
        Args:
            channel_ids: List of YouTube channel IDs (max 50)
        
        Returns:
            dict: Channel details including statistics
        """
        if len(channel_ids) > 50:
            raise YouTubeAPIError("Maximum 50 channel IDs per request")
        
        params = {
            'part': 'snippet,statistics,brandingSettings',
            'id': ','.join(channel_ids)
        }
        
        return self._make_request('channels', params)
    
    def get_video_comments(
        self,
        video_id: str,
        max_results: int = 50,
        page_token: str = None
    ) -> Dict:
        """
        Get comments for a video.
        
        Args:
            video_id: YouTube video ID
            max_results: Maximum results (1-100)
            page_token: Page token for pagination
        
        Returns:
            dict: Comments thread
        """
        params = {
            'part': 'snippet',
            'videoId': video_id,
            'maxResults': max_results,
            'order': 'relevance'
        }
        
        if page_token:
            params['pageToken'] = page_token
        
        return self._make_request('commentThreads', params)
    
    def search_educational_videos(
        self,
        grade: str,
        subject: str,
        chapter: str = None,
        lesson: str = None,
        trainer: str = None,
        language: str = 'ar',
        max_results: int = 50
    ) -> List[Dict]:
        """
        Search for educational videos based on criteria.
        
        Args:
            grade: Grade level (grade-10, grade-11)
            subject: Subject name
            chapter: Chapter/unit name
            lesson: Lesson name
            trainer: Trainer/instructor name
            language: Language code (ar, en, fr)
            max_results: Maximum results
        
        Returns:
            list: List of formatted video data
        """
        if grade not in VALID_GRADES:
            raise YouTubeAPIError(f"Invalid grade: {grade}")
        
        # Build search query
        query_parts = []
        
        # Add grade-specific terms
        grade_terms = {
            'grade-10': ['الصف الأول الثانوي', 'أولى ثانوي', 'grade 10', 'first secondary'],
            'grade-11': ['الصف الثاني الثانوي', 'ثانية ثانوي', 'grade 11', 'second secondary'],
            'grade-12': ['الصف الثالث الثانوي', 'ثالثة ثانوي', 'grade 12', 'third secondary', 'ثانوية عامة']
        }
        query_parts.extend(grade_terms.get(grade, []))
        
        # Add subject
        subject_terms = self._get_subject_search_terms(subject, language)
        query_parts.extend(subject_terms)
        
        # Add chapter if provided
        if chapter:
            query_parts.append(chapter)
        
        # Add lesson if provided
        if lesson:
            query_parts.append(lesson)
        
        # Add trainer if provided
        if trainer:
            query_parts.append(trainer)
        
        # Build final query
        query = ' '.join(query_parts)
        
        # Search videos
        results = self.search_videos(query, max_results=max_results)
        
        # Format results
        videos = []
        if 'items' in results:
            video_ids = [item['id']['videoId'] for item in results['items'] if 'videoId' in item.get('id', {})]
            
            if video_ids:
                # Get detailed video info
                details = self.get_video_details(video_ids)
                
                for item in details.get('items', []):
                    video_data = self._format_video_data(item, grade, subject, language)
                    videos.append(video_data)
        
        return videos
    
    def _get_subject_search_terms(self, subject: str, language: str = 'ar') -> List[str]:
        """
        Get search terms for a subject in specified language.
        
        Args:
            subject: Subject name
            language: Language code
        
        Returns:
            list: Search terms for the subject
        """
        subject_terms = {
            'mathematics': {
                'ar': ['رياضيات', 'الرياضيات', 'math'],
                'en': ['mathematics', 'math'],
                'fr': ['mathématiques', 'math']
            },
            'physics': {
                'ar': ['فيزياء', 'الفيزياء', 'physics'],
                'en': ['physics'],
                'fr': ['physique']
            },
            'chemistry': {
                'ar': ['كيمياء', 'الكيمياء', 'chemistry'],
                'en': ['chemistry'],
                'fr': ['chimie']
            },
            'biology': {
                'ar': ['أحياء', 'الأحياء', 'biology'],
                'en': ['biology'],
                'fr': ['biologie']
            },
            'arabic_language': {
                'ar': ['لغة عربية', 'اللغة العربية', 'عربي'],
                'en': ['arabic language'],
                'fr': ['langue arabe']
            },
            'english_language': {
                'ar': ['لغة إنجليزية', 'إنجليزي', 'english'],
                'en': ['english language', 'english'],
                'fr': ['langue anglaise']
            },
            'french_language': {
                'ar': ['لغة فرنسية', 'فرنسي'],
                'en': ['french language'],
                'fr': ['langue française', 'français']
            },
            'history': {
                'ar': ['تاريخ', 'التاريخ'],
                'en': ['history'],
                'fr': ['histoire']
            },
            'geography': {
                'ar': ['جغرافيا', 'الجغرافيا'],
                'en': ['geography'],
                'fr': ['géographie']
            },
            'philosophy': {
                'ar': ['فلسفة', 'الفلسفة', 'فلسفة ومنطق'],
                'en': ['philosophy'],
                'fr': ['philosophie']
            },
            'integrated_science': {
                'ar': ['علوم متكاملة', 'العلوم المتكاملة'],
                'en': ['integrated science'],
                'fr': ['sciences intégrées']
            },
            'programming_ai': {
                'ar': ['برمجة', 'ذكاء اصطناعي', 'البرمجة والذكاء الاصطناعي'],
                'en': ['programming', 'artificial intelligence', 'AI'],
                'fr': ['programmation', 'intelligence artificielle']
            }
        }
        
        return subject_terms.get(subject, {}).get(language, [subject])
    
    def _format_video_data(
        self,
        item: Dict,
        grade: str = None,
        subject: str = None,
        language: str = 'ar'
    ) -> Dict:
        """
        Format video data from API response.
        
        Args:
            item: Video item from API
            grade: Grade level
            subject: Subject name
            language: Language code
        
        Returns:
            dict: Formatted video data
        """
        snippet = item.get('snippet', {})
        content_details = item.get('contentDetails', {})
        statistics = item.get('statistics', {})
        
        # Parse duration
        duration_str = content_details.get('duration', 'PT0S')
        duration_seconds = self._parse_duration(duration_str)
        
        # Get thumbnails
        thumbnails = snippet.get('thumbnails', {})
        thumbnail_url = (
            thumbnails.get('maxres', {}).get('url') or
            thumbnails.get('high', {}).get('url') or
            thumbnails.get('medium', {}).get('url') or
            thumbnails.get('default', {}).get('url', '')
        )
        
        # Parse published date
        published_at = snippet.get('publishedAt')
        if published_at:
            try:
                published_at = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
            except:
                published_at = None
        
        return {
            'youtube_video_id': item.get('id'),
            'title': snippet.get('title', ''),
            'short_description': (snippet.get('description', '') or '')[:500],
            'long_description': snippet.get('description', ''),
            'channel_id': snippet.get('channelId'),
            'channel_title': snippet.get('channelTitle', ''),
            'grade': grade,
            'subject': subject,
            'language': language,
            'duration_seconds': duration_seconds,
            'duration_formatted': self._format_duration(duration_seconds),
            'thumbnail_url': thumbnail_url,
            'video_url': f"https://www.youtube.com/watch?v={item.get('id')}",
            'view_count': int(statistics.get('viewCount', 0)),
            'like_count': int(statistics.get('likeCount', 0)),
            'comment_count': int(statistics.get('commentCount', 0)),
            'favorite_count': int(statistics.get('favoriteCount', 0)),
            'tags': json.dumps(snippet.get('tags', [])),
            'captions_available': content_details.get('caption', 'false') == 'true',
            'hd_available': 'hd' in content_details.get('definition', 'sd'),
            'published_at': published_at,
            'difficulty_level': self._estimate_difficulty(snippet.get('title', ''), snippet.get('description', ''))
        }
    
    def _parse_duration(self, duration: str) -> int:
        """
        Parse ISO 8601 duration to seconds.
        
        Args:
            duration: ISO 8601 duration string (e.g., PT10M30S)
        
        Returns:
            int: Duration in seconds
        """
        import re
        
        if not duration:
            return 0
        
        hours = 0
        minutes = 0
        seconds = 0
        
        # Match hours
        h_match = re.search(r'(\d+)H', duration)
        if h_match:
            hours = int(h_match.group(1))
        
        # Match minutes
        m_match = re.search(r'(\d+)M', duration)
        if m_match:
            minutes = int(m_match.group(1))
        
        # Match seconds
        s_match = re.search(r'(\d+)S', duration)
        if s_match:
            seconds = int(s_match.group(1))
        
        return hours * 3600 + minutes * 60 + seconds
    
    def _format_duration(self, seconds: int) -> str:
        """
        Format seconds to HH:MM:SS.
        
        Args:
            seconds: Duration in seconds
        
        Returns:
            str: Formatted duration
        """
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"
    
    def _estimate_difficulty(self, title: str, description: str) -> str:
        """
        Estimate video difficulty based on title and description.
        
        Args:
            title: Video title
            description: Video description
        
        Returns:
            str: Difficulty level (beginner, intermediate, advanced)
        """
        text = f"{title} {description}".lower()
        
        beginner_keywords = ['مقدمة', 'أساسيات', 'intro', 'basic', 'beginner', 'للمبتدئين', 'أساسي']
        advanced_keywords = ['متقدم', 'عميق', 'advanced', 'expert', 'complex', 'تفصيلي']
        
        if any(kw in text for kw in advanced_keywords):
            return 'advanced'
        elif any(kw in text for kw in beginner_keywords):
            return 'beginner'
        return 'intermediate'
    
    def get_all_playlist_videos(self, playlist_id: str) -> List[Dict]:
        """
        Get all videos from a playlist (handles pagination).
        
        Args:
            playlist_id: YouTube playlist ID
        
        Returns:
            list: All playlist items
        """
        all_items = []
        page_token = None
        
        while True:
            results = self.get_playlist_items(playlist_id, page_token=page_token)
            
            if 'items' in results:
                all_items.extend(results['items'])
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        
        return all_items


# Convenience function for quick searches
def search_videos_for_grade(
    grade: str,
    subject: str = None,
    max_results: int = 50
) -> List[Dict]:
    """
    Quick search for educational videos.
    
    Args:
        grade: Grade level
        subject: Subject name (optional)
        max_results: Maximum results
    
    Returns:
        list: Video results
    """
    api = YouTubeAPI()
    
    if subject:
        return api.search_educational_videos(grade, subject, max_results=max_results)
    else:
        # Search all subjects for the grade
        all_videos = []
        subjects = SUBJECTS_BY_GRADE.get(grade, [])
        
        for subj in subjects[:5]:  # Limit to first 5 subjects
            try:
                videos = api.search_educational_videos(grade, subj, max_results=10)
                all_videos.extend(videos)
            except YouTubeAPIError:
                continue
        
        return all_videos
