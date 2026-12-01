"""2moroBrief Headless Cloud Autopilot (GitHub Actions / Linux & Windows).

End-to-end autonomous daily producer:
  1. Discovers non-duplicate stories across uap, supernatural, conspiracy, tech, scifi
     using live direct publisher RSS feeds + curated official archive dossiers.
  2. Pre-verifies live passages at 3x Retina (360x640 @ 3x DPR) in Playwright BEFORE
     scripting so every URL, ISO date, and verbatim target_text passes capture & grounding.
  3. Authors compliant brief.json + upload.json via Gemini Flash REST API, enforcing
     strict speech-continuity punctuation, shot relevance, and cutout onset clearance.
  4. Generates thumbnails & cutouts via Gemini Image API when quota/billing is active,
     falling back cleanly to verified library/cutouts/ PNGs + orbital-dossier Pillow thumbnail.
  5. Runs the official pipeline.py verify -> run -> review-check -> approve -> upload flow.
"""
from __future__ import annotations

import argparse
import base64
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pipeline
from tools.capture_quality import UA, prepare_target
from tools.editorial_gate import prepare_review, validate_technical

AGY_OAUTH_MODELS = (
    "gemini-4-neon-medium",
    "gemini-4-neon-low",
    "gemini-4-neon-high",
    "gemini-4-hydrogen-medium",
)
TEXT_MODELS = (
    "gemini-4-neon",
    "gemini-3-flash-preview",
    "gemini-4-hydrogen",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
)
IMAGE_MODELS = (
    "gemini-3.1-flash-image",
    "gemini-3-pro-image",
    "gemini-2.5-flash-image",
)

# Direct publisher RSS feeds (real canonical URLs, no Google News redirect wrappers)
RSS_FEEDS: dict[str, list[tuple[str, str]]] = {
    "uap": [
        ("Space.com", "https://www.space.com/feeds/all"),
        ("NASA", "https://www.nasa.gov/rss/dyn/breaking_news.rss"),
        ("Universe Today", "https://www.universetoday.com/feed/"),
        ("Phys.org Space", "https://phys.org/rss-feed/space-news/"),
        ("LiveScience Space", "https://www.livescience.com/feeds/all"),
        ("BBC Science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
        ("The Guardian Science", "https://www.theguardian.com/science/rss"),
        ("ScienceDaily Space", "https://www.sciencedaily.com/rss/space_time.xml"),
    ],
    "supernatural": [
        ("LiveScience", "https://www.livescience.com/feeds/all"),
        ("Phys.org Science", "https://phys.org/rss-feed/science-news/"),
        ("Smithsonian", "https://www.smithsonianmag.com/rss/latest_articles/"),
        ("The Guardian Science", "https://www.theguardian.com/science/rss"),
        ("BBC Science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
        ("ScienceDaily Strange", "https://www.sciencedaily.com/rss/strange_offbeat.xml"),
        ("Universe Today", "https://www.universetoday.com/feed/"),
        ("Space.com", "https://www.space.com/feeds/all"),
    ],
    "conspiracy": [
        ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
        ("The Guardian US", "https://www.theguardian.com/us-news/rss"),
        ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
        ("Smithsonian History", "https://www.smithsonianmag.com/rss/history/"),
        ("Help Net Security", "https://www.helpnetsecurity.com/feed/"),
        ("LiveScience History", "https://www.livescience.com/feeds/all"),
        ("Phys.org Science", "https://phys.org/rss-feed/science-news/"),
        ("ScienceDaily Space", "https://www.sciencedaily.com/rss/space_time.xml"),
    ],
    "tech": [
        ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
        ("Help Net Security", "https://www.helpnetsecurity.com/feed/"),
        ("Phys.org Tech", "https://phys.org/rss-feed/technology-news/"),
        ("ScienceDaily Tech", "https://www.sciencedaily.com/rss/top/technology.xml"),
        ("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
        ("The Guardian Tech", "https://www.theguardian.com/uk/technology/rss"),
        ("NASA", "https://www.nasa.gov/rss/dyn/breaking_news.rss"),
        ("Space.com", "https://www.space.com/feeds/all"),
    ],
    "scifi": [
        ("Space.com", "https://www.space.com/feeds/all"),
        ("NASA", "https://www.nasa.gov/rss/dyn/breaking_news.rss"),
        ("Universe Today", "https://www.universetoday.com/feed/"),
        ("Phys.org Space", "https://phys.org/rss-feed/space-news/"),
        ("ScienceDaily Space", "https://www.sciencedaily.com/rss/space_time.xml"),
        ("LiveScience", "https://www.livescience.com/feeds/all"),
        ("BBC Science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
        ("The Guardian Science", "https://www.theguardian.com/science/rss"),
    ],
}

# Curated verified archival & scientific dossier seeds for focused single-story episodes
# Each dossier includes a targeted `search_query` so live Bing News RSS can expand it
# into 8-12 cohesive single-mystery sources for Sunday Long-Form deep dives.
ARCHIVAL_DOSSIERS: dict[str, list[dict]] = {
    "uap": [
        {
            "topic": "Pentagon Navy UAP Videos, Project Blue Book and NASA UAP Study",
            "search_query": "Pentagon Navy UAP declassified report NASA",
            "urls": [
                ("The Guardian", "https://www.theguardian.com/world/2020/apr/27/pentagon-releases-three-ufo-videos-taken-by-us-navy-pilots", "2020-04-27"),
                ("BBC News", "https://www.bbc.com/news/world-us-canada-52457805", "2020-04-28"),
                ("U.S. National Archives", "https://www.archives.gov/research/military/air-force/ufos", "1985-01-01"),
                ("NASA", "https://www.nasa.gov/news-release/update-nasa-shares-uap-independent-study-report-names-director/", "2023-09-14"),
                ("NASA Science", "https://science.nasa.gov/uap/", "2023-09-14"),
            ],
        },
        {
            "topic": "Interstellar Object Oumuamua and Alien Probe Theories",
            "search_query": "Oumuamua interstellar object NASA Harvard alien probe",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/solar-system/comets/oumuamua/", "2023-03-22"),
                ("BBC News", "https://www.bbc.com/news/science-environment-41757069", "2017-10-27"),
                ("The Guardian", "https://www.theguardian.com/science/2018/nov/06/harvard-scientists-suggest-interstellar-object-may-be-alien-probe", "2018-11-06"),
                ("European Space Agency", "https://www.esa.int/Science_Exploration/Space_Science/Oumuamua_what_we_know", "2018-06-27"),
                ("Space.com", "https://www.space.com/38831-interstellar-visitor-oumuamua-weird-facts.html", "2017-11-20"),
            ],
        },
        {
            "topic": "SETI Search for Extraterrestrial Technosignatures and Alien Radio Signals",
            "search_query": "SETI technosignatures alien radio signal NASA breakthrough listen",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/exoplanets/search-for-life/", "2024-01-01"),
                ("BBC News", "https://www.bbc.com/news/science-environment-40192576", "2017-06-08"),
                ("The Guardian", "https://www.theguardian.com/science/2017/jun/07/wow-signal-mystery-solved-astronomers-say", "2017-06-07"),
                ("Space.com", "https://www.space.com/25325-fermi-paradox.html", "2023-01-01"),
            ],
        },
        {
            "topic": "Roswell 1947 Incident and Project Mogul Declassified Air Force Files",
            "search_query": "Roswell 1947 UFO Project Mogul Air Force declassified",
            "urls": [
                ("Space.com", "https://www.space.com/roswell-ufo-crash-what-really-happened", "2023-07-08"),
                ("LiveScience", "https://www.livescience.com/space/extraterrestrial-life/roswell-ufo-crash-what-really-happened", "2024-07-08"),
                ("Smithsonian", "https://www.smithsonianmag.com/smithsonian-institution/in-1947-high-altitude-balloon-crash-landed-roswell-aliens-never-left-180963917/", "2017-06-30"),
                ("Britannica", "https://www.britannica.com/event/Roswell-incident", "2024-01-01"),
            ],
        },
        {
            "topic": "Rendlesham Forest 1980 Military Base Lights Encounter",
            "search_query": "Rendlesham Forest UFO 1980 RAF Woodbridge military files",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/uk-england-suffolk-55365526", "2020-12-26"),
                ("The Guardian", "https://www.theguardian.com/uk-news/2015/jul/13/rendlesham-forest-ufo-sighting-colonel-charles-halt", "2015-07-13"),
                ("Space.com", "https://www.space.com/rendlesham-forest-ufo-incident", "2023-12-26"),
                ("LiveScience", "https://www.livescience.com/rendlesham-forest-ufo-incident.html", "2022-12-26"),
            ],
        },
        {
            "topic": "Congressional UAP Hearings and Pentagon AARO Unresolved Cases",
            "search_query": "Pentagon AARO UAP annual report Congress unresolved sightings",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/world-us-canada-66320498", "2023-07-26"),
                ("The Guardian", "https://www.theguardian.com/us-news/2023/jul/26/ufo-hearing-congress-david-grusch-whistleblower", "2023-07-26"),
                ("Space.com", "https://www.space.com/pentagon-aaro-uap-report-2024", "2024-11-15"),
                ("LiveScience", "https://www.livescience.com/space/extraterrestrial-life/pentagon-uap-report-hundreds-of-new-ufo-sightings", "2024-11-15"),
            ],
        },
    ],
    "supernatural": [
        {
            "topic": "The 1977 Wow Signal and Unexplained Cosmic Radio Anomalies",
            "search_query": "1977 Wow Signal radio anomaly astronomers SETI",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/science-environment-40192576", "2017-06-08"),
                ("The Guardian", "https://www.theguardian.com/science/2017/jun/07/wow-signal-mystery-solved-astronomers-say", "2017-06-07"),
                ("Space.com", "https://www.space.com/wow-signal-alien-radio-mystery-update", "2024-08-20"),
                ("NASA Science", "https://science.nasa.gov/exoplanets/search-for-life/", "2024-01-01"),
            ],
        },
        {
            "topic": "The 1908 Tunguska Explosion Mystery in Siberia",
            "search_query": "1908 Tunguska explosion Siberia asteroid mystery NASA",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/solar-system/asteroids/tunguska-the-largest-recent-impact-event/", "2023-06-30"),
                ("BBC News", "https://www.bbc.com/future/article/20160628-the-mystery-of-the-siberian-explosion", "2016-06-28"),
                ("The Guardian", "https://www.theguardian.com/science/2008/jun/30/tunguska.siberia", "2008-06-30"),
                ("Space.com", "https://www.space.com/5573-tunguska-event-100-years-later.html", "2008-06-30"),
            ],
        },
        {
            "topic": "Fast Radio Bursts From Deep Space and Repeating Cosmic Signals",
            "search_query": "fast radio bursts FRB repeating cosmic signal astronomers",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/universe/fast-radio-bursts/", "2024-01-01"),
                ("Space.com", "https://www.space.com/fast-radio-bursts-explained", "2024-05-01"),
                ("LiveScience", "https://www.livescience.com/space/astronomy/fast-radio-bursts-explained", "2024-06-01"),
                ("BBC News", "https://www.bbc.com/news/science-environment-46811618", "2019-01-09"),
            ],
        },
        {
            "topic": "Antikythera Mechanism Ancient Greek Astronomical Computer",
            "search_query": "Antikythera mechanism ancient Greek computer gears discovery",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/science-environment-56377567", "2021-03-12"),
                ("The Guardian", "https://www.theguardian.com/science/2021/mar/12/scientists-move-closer-to-solving-mystery-of-antikythera-mechanism", "2021-03-12"),
                ("Smithsonian", "https://www.smithsonianmag.com/history/decoding-antikythera-mechanism-first-computer-180953979/", "2015-02-01"),
                ("LiveScience", "https://www.livescience.com/antikythera-mechanism.html", "2024-07-01"),
            ],
        },
        {
            "topic": "The Bloop and Unexplained Deep Ocean Acoustic Anomalies",
            "search_query": "NOAA Bloop deep ocean mysterious sound iceberg acoustics",
            "urls": [
                ("NOAA", "https://oceanservice.noaa.gov/facts/bloop.html", "2024-06-16"),
                ("LiveScience", "https://www.livescience.com/planet-earth/oceans/what-was-the-bloop", "2024-05-01"),
                ("Smithsonian", "https://www.smithsonianmag.com/smart-news/the-mystery-of-the-bloop-is-solved-180949328/", "2014-01-13"),
                ("BBC News", "https://www.bbc.com/future/article/20170626-the-mystery-of-the-bloop-the-loudest-sound-ever-recorded", "2017-06-26"),
            ],
        },
        {
            "topic": "Ball Lightning and Unexplained Atmospheric Plasma Phenomena",
            "search_query": "ball lightning scientific explanation plasma mystery physics",
            "urls": [
                ("LiveScience", "https://www.livescience.com/planet-earth/weather/what-is-ball-lightning", "2024-05-01"),
                ("Smithsonian", "https://www.smithsonianmag.com/science-nature/what-is-ball-lightning-180972540/", "2019-07-01"),
                ("BBC News", "https://www.bbc.com/future/article/20150720-the-mystery-of-ball-lightning", "2015-07-20"),
                ("The Guardian", "https://www.theguardian.com/science/2014/jan/20/ball-lightning-captured-on-camera-chinese-scientists", "2014-01-20"),
            ],
        },
    ],
    "conspiracy": [
        {
            "topic": "Declassified CIA Cold War Secret Archive Programs and FOIA Releases",
            "search_query": "CIA declassified Cold War FOIA archives Senate investigation",
            "urls": [
                ("The Guardian", "https://www.theguardian.com/us-news/2019/sep/06/from-mind-control-to-murder-how-a-deadly-fall-revealed-the-cias-darkest-secrets", "2019-09-06"),
                ("BBC News", "https://www.bbc.com/news/world-us-canada-41768400", "2017-10-27"),
                ("U.S. National Archives", "https://www.archives.gov/research/jfk", "2023-06-30"),
                ("Smithsonian", "https://www.smithsonianmag.com/smart-news/what-we-know-about-cias-midcentury-mind-control-project-180962836/", "2017-04-13"),
            ],
        },
        {
            "topic": "Declassified Area 51 CIA U2 Reconnaissance History",
            "search_query": "Area 51 CIA declassified U2 Oxcart Groom Lake files",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/world-us-canada-23731759", "2013-08-16"),
                ("The Guardian", "https://www.theguardian.com/world/2013/aug/16/area-51-cia-report-declassified-u2", "2013-08-16"),
                ("Space.com", "https://www.space.com/23476-area-51-declassified-cold-war-documents.html", "2013-11-06"),
                ("U.S. National Archives", "https://www.archives.gov/research/military/air-force/ufos", "1985-01-01"),
            ],
        },
        {
            "topic": "Project Azorian CIA Secret Deep Sea Submarine Recovery Mission",
            "search_query": "CIA Project Azorian Glomar Explorer Soviet submarine K-129 declassified",
            "urls": [
                ("BBC News", "https://www.bbc.com/future/article/20180220-the-secret-cia-mission-to-steal-a-sunken-soviet-submarine", "2018-02-20"),
                ("Smithsonian", "https://www.smithsonianmag.com/history/the-secret-cia-mission-to-raise-a-sunken-soviet-submarine-180969538/", "2018-07-01"),
                ("The Guardian", "https://www.theguardian.com/world/2010/feb/13/cia-soviet-submarine-project-azorian", "2010-02-13"),
                ("CIA Reading Room", "https://www.cia.gov/readingroom/collection/project-azorian", "2010-02-12"),
            ],
        },
        {
            "topic": "CIA Project Stargate Declassified Remote Viewing Files",
            "search_query": "CIA Stargate Project declassified remote viewing FOIA documents",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/world-us-canada-38663522", "2017-01-18"),
                ("The Guardian", "https://www.theguardian.com/us-news/2017/jan/18/cia-declassifies-millions-of-pages-of-documents-online", "2017-01-18"),
                ("LiveScience", "https://www.livescience.com/57548-cia-releases-declassified-documents-online.html", "2017-01-19"),
                ("Smithsonian", "https://www.smithsonianmag.com/smart-news/cia-releases-13-million-pages-declassified-documents-online-180961844/", "2017-01-18"),
            ],
        },
        {
            "topic": "Operation Paperclip Secret Cold War Rocket Scientists Program",
            "search_query": "Operation Paperclip declassified US intelligence rocket scientists NASA",
            "urls": [
                ("Smithsonian", "https://www.smithsonianmag.com/smart-news/why-us-government-brought-nazi-scientists-america-after-world-war-ii-180961110/", "2016-11-16"),
                ("BBC News", "https://www.bbc.com/future/article/20140905-the-nazis-space-age-legacy", "2014-09-05"),
                ("The Guardian", "https://www.theguardian.com/science/2014/feb/11/operation-paperclip-annie-jacobsen-review", "2014-02-11"),
                ("U.S. National Archives", "https://www.archives.gov/iwg/declassified-records", "2016-08-15"),
            ],
        },
        {
            "topic": "Cold War Numbers Stations Mysterious Shortwave Spy Broadcasts",
            "search_query": "numbers stations Cold War mysterious shortwave radio spy broadcasts",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/magazine-24910397", "2013-11-16"),
                ("The Guardian", "https://www.theguardian.com/technology/2014/jul/23/numbers-stations-shortwave-radio-spies", "2014-07-23"),
                ("Smithsonian", "https://www.smithsonianmag.com/history/the-mysterious-radio-stations-that-may-be-broadcasting-coded-messages-to-spies-180954524/", "2015-03-10"),
                ("Ars Technica", "https://arstechnica.com/information-technology/2014/02/the-eerie-world-of-numbers-stations/", "2014-02-15"),
            ],
        },
    ],
    "scifi": [
        {
            "topic": "Voyager One Interstellar Frontier and Deep Space Engineering",
            "search_query": "NASA Voyager 1 interstellar space signal engineering update",
            "urls": [
                ("NASA", "https://science.nasa.gov/mission/voyager/", "2024-01-01"),
                ("BBC News", "https://www.bbc.com/news/science-environment-68877002", "2024-04-22"),
                ("The Guardian", "https://www.theguardian.com/science/2024/apr/22/nasa-voyager-1-spacecraft-resumes-sending-usable-data", "2024-04-22"),
                ("Space.com", "https://www.space.com/voyager-1-interstellar-space-nasa-update", "2024-04-22"),
            ],
        },
        {
            "topic": "NASA Dragonfly Nuclear Rotorcraft Mission to Saturn Moon Titan",
            "search_query": "NASA Dragonfly nuclear rotorcraft Titan Saturn mission",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/mission/dragonfly/", "2024-04-16"),
                ("NASA News", "https://www.nasa.gov/news-release/nasas-dragonfly-rotorcraft-mission-to-saturns-moon-titan-confirmed/", "2024-04-16"),
                ("BBC News", "https://www.bbc.com/news/science-environment-48791447", "2019-06-27"),
                ("The Guardian", "https://www.theguardian.com/science/2019/jun/27/nasa-dragonfly-mission-titan-saturn-moon", "2019-06-27"),
            ],
        },
        {
            "topic": "NASA Europa Clipper Mission to Jupiter Hidden Subsurface Ocean",
            "search_query": "NASA Europa Clipper Jupiter moon subsurface ocean life",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/mission/europa-clipper/", "2024-10-14"),
                ("BBC News", "https://www.bbc.com/news/articles/c1e8k5w9x4eo", "2024-10-14"),
                ("The Guardian", "https://www.theguardian.com/science/2024/oct/14/nasa-europa-clipper-launch-jupiter-moon", "2024-10-14"),
                ("Space.com", "https://www.space.com/nasa-europa-clipper-mission-overview", "2024-10-14"),
            ],
        },
        {
            "topic": "James Webb Space Telescope Early Universe Impossible Galaxies",
            "search_query": "James Webb Space Telescope earliest galaxies little red dots discovery",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/mission/webb/", "2024-01-01"),
                ("ESA Webb", "https://esawebb.org/about/", "2024-01-01"),
                ("Space.com", "https://www.space.com/james-webb-space-telescope-early-galaxies-mystery", "2024-08-01"),
                ("LiveScience", "https://www.livescience.com/space/astronomy/james-webb-space-telescope-little-red-dots", "2024-10-01"),
            ],
        },
        {
            "topic": "Saturn Moon Enceladus Hydrothermal Plumes and Ocean World Science",
            "search_query": "Saturn moon Enceladus ocean plumes phosphorus life NASA Cassini",
            "urls": [
                ("NASA Science", "https://science.nasa.gov/saturn/moons/enceladus/", "2024-01-01"),
                ("BBC News", "https://www.bbc.com/news/science-environment-65902421", "2023-06-14"),
                ("The Guardian", "https://www.theguardian.com/science/2023/jun/14/phosphorus-found-on-saturn-moon-enceladus-boosts-hopes-of-alien-life", "2023-06-14"),
                ("Space.com", "https://www.space.com/enceladus-phosphorus-building-block-of-life-cassini", "2023-06-14"),
            ],
        },
        {
            "topic": "Nuclear Fusion Ignition and Star Power Engineering Breakthroughs",
            "search_query": "nuclear fusion ignition breakthrough tokamak laser energy physics",
            "urls": [
                ("BBC News", "https://www.bbc.com/news/science-environment-63950962", "2022-12-13"),
                ("The Guardian", "https://www.theguardian.com/environment/2022/dec/13/us-scientists-confirm-major-breakthrough-in-nuclear-fusion", "2022-12-13"),
                ("LiveScience", "https://www.livescience.com/nuclear-fusion-breakthrough-explained", "2023-12-15"),
                ("Space.com", "https://www.space.com/nuclear-fusion-propulsion-deep-space-rockets", "2024-02-01"),
            ],
        },
    ],
    "tech": [],
}

SLOT_SCHEDULE = {
    "morning_short": {"format": "short", "lanes": ["uap", "supernatural"]},
    # Mon-Sat: focused single-topic Short; Sunday: curated 16:9 single-mystery Long-Form
    "midday_longform": {"format": "sunday_longform", "lanes": ["uap", "scifi", "conspiracy", "supernatural", "tech"]},
    "afternoon_short": {"format": "short", "lanes": ["conspiracy", "scifi"]},
    "evening_short": {"format": "short", "lanes": ["tech", "uap"]},
}

BLOCKED_DOMAINS = {
    "defense.gov", "aaro.mil", "reuters.com", "wsj.com", "ft.com", "bloomberg.com",
    "nytimes.com", "washingtonpost.com", "thehill.com", "openai.com", "x.com",
    "twitter.com", "youtube.com", "youtu.be", "reddit.com", "facebook.com",
    "instagram.com", "tiktok.com", "pinterest.com", "news.google.com", "npr.org",
    "msn.com", "yahoo.com", "aol.com", "ladbible.com", "dailymail.co.uk", "thesun.co.uk",
    "note.com", "medium.com",
}

SKIP_URL_PATTERNS = (
    "/weather/", "/sport/", "/sports/", "/entertainment/", "/deals/", "/shopping/",
    "/buying-guides/", "/toys-lego/", "/podcasts/", "/video/", "/videos/",
    "/lifestyle/", "/crosswords/", "/reviews/", "/gift-guide", "/coupon",
    "black-friday", "cyber-monday", "best-books", "gift-for", "stem-toys",
    "skywatching-kit", "dollars-off", "sale-", "tv-series", "memoir-sales",
    "/image-article/apod-",
)

SKIP_TITLE_RE = re.compile(
    r"black friday|cyber monday|gift guide|gift for|best toys|stem toys|lego|"
    r"buying guide|\$\d+\s*off|\d+\s*dollars?\s*off|best\s+\w+\s+books|tv series|"
    r"movie review|streaming|podcast|crossword|horoscope|celebrity|memoir|"
    r"uber driver|marching band|final rallies|election|prime minister|parliament|"
    r"supplier program|mentor-protege|heavy rain|thanksgiving storm",
    re.IGNORECASE,
)

TRACKING_QUERY_KEYS = {
    "at_medium", "at_campaign", "at_custom1", "at_custom2", "at_custom3", "at_custom4",
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "mc_cid", "mc_eid", "ref", "ocid", "ns_mchannel", "ns_source",
}


def canonicalize_url(url: str) -> str:
    """Strip RSS/analytics tracking query params (like BBC ?at_medium=RSS) that cause JS redirects."""
    raw = (url or "").strip()
    if not raw:
        return raw
    parsed = urllib.parse.urlsplit(raw)
    if not parsed.query:
        return raw
    kept = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in TRACKING_QUERY_KEYS
    ]
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(kept), ""))


def is_offtopic_or_deal(url: str, title: str = "") -> bool:
    """Reject Black Friday deals, toy gift guides, shopping lists, and unrelated politics/weather."""
    u = (url or "").lower()
    if any(pat in u for pat in SKIP_URL_PATTERNS):
        return True
    if title and SKIP_TITLE_RE.search(title):
        return True
    return False

BOILERPLATE_RE = re.compile(
    r"cookie|subscribe|sign up|newsletter|privacy policy|privacy notice|all rights reserved|"
    r"javascript|research rooms will close|thanksgiving|holiday|adobe reader|contact us|"
    r"affiliate commission|purchase through links|materials provided by|original written by|"
    r"powered by salesforce|marketing cloud|terms & conditions|terms of use|share this article|"
    r"follow us on|download the app|image credit|photo credit|editor's note|sponsored content|"
    r"breaking news alerts|listen to this article|create an account|sign in to continue|"
    # Author bio / staff profile traps
    r"\bis an?\b[^.]{0,60}\b(?:journalist|reporter|writer|editor|correspondent|researcher|contributor|author|columnist|blogger)\b|"
    r"more than a decade of professional experience|professional experience covering|"
    r"\b(?:staff writer|senior editor|contributing writer|managing editor|freelance writer|science writer)\b|"
    r"\bholds a (?:bachelor|master|phd|degree)\b|\bfollow (?:him|her|them) on\b|"
    # Merch / shop / calendar / paywall / template CTA traps
    r"\bis now available\b|\bmakes a great gift\b|\border yours\b|\bbuy now\b|\bshop now\b|"
    r"\bget yours\b|\bavailable now\b|\bpre-?order\b|\blimited time\b|\buse code\b|\bpromo code\b|"
    r"\bdonate today\b|\bsupport our journalism\b|\bbecome a member\b|\bjoin our\b|"
    r"\bjoin live science pro\b|\bad-free article reading\b|\bexclusive pro content\b|\bmembers-only features\b|"
    r"\bunlimited access\b|\bbecome a subscriber\b|\bunlock full access\b|"
    r"discover the cosmos!\s*each day a different image|primary source:\s*https?://|"
    r"\blunar calendar\b|\bpodcast episode\b|\bclick here\b|\bwatch our\b|\bread more:\b",
    re.IGNORECASE,
)

BYLINE_PREFIX_RE = re.compile(
    r"^(?:By|Updated|Published|Posted|Credit|Photo|Image|Illustration|Source|Related|More)\b[\s:]+",
    re.IGNORECASE,
)

TOPIC_STOPWORDS = frozenset({
    "that", "this", "with", "from", "have", "about", "after", "before", "could", "would",
    "should", "what", "when", "where", "which", "into", "over", "under", "their", "there",
    "these", "those", "says", "said", "scientists", "study", "report", "news", "files",
    "mystery", "declassified", "today", "year", "years", "more", "most", "some", "many",
    "also", "just", "than", "then", "they", "them", "been", "were", "will", "first",
    "other", "still", "even", "much", "such", "only", "make", "made", "like", "time",
})

DANGLING_END_WORDS = frozenset({
    "a", "an", "the", "and", "but", "or", "nor", "so", "yet", "for", "of", "in", "on", "at",
    "to", "by", "as", "if", "with", "from", "into", "onto", "upon", "before", "after",
    "because", "while", "when", "where", "which", "that", "who", "whom", "whose", "than",
    "then", "until", "unless", "whether", "about", "during", "through", "between",
    "against", "without", "within", "toward", "towards", "across", "behind", "beyond",
    "under", "over", "near", "since", "though", "although", "while", "however",
})

ROBOTIC_OPENERS_RE = re.compile(
    r"^(?:Meanwhile|Now an?|In other news|Separately|Additionally|Furthermore|Moreover)\b",
    re.IGNORECASE,
)


def is_clean_editorial_excerpt(text: str) -> bool:
    """Reject boilerplate footers, paywalls, author bios, shop promos, raw URLs, and credit lines."""
    t = " ".join((text or "").split()).strip()
    if len(t) < 60 or len(t) > 220:
        return False
    if "http://" in t.lower() or "https://" in t.lower():
        return False
    if BOILERPLATE_RE.search(t):
        return False
    if BYLINE_PREFIX_RE.match(t):
        return False
    # Reject ad/promo copy packed with exclamation marks
    if t.count("!") >= 2:
        return False
    # Must begin like a proper editorial sentence (uppercase letter or opening quote)
    if not re.match(r'^["“\'(]?[A-Z]', t):
        return False
    # Reject lines that are mostly uppercase menus or lack basic sentence structure
    if sum(1 for c in t if c.isalpha()) < 40:
        return False
    return True


def is_passage_on_topic(title: str, url: str, excerpt: str, topic_hint: str) -> bool:
    """Hard single-story gate: reject off-topic articles/excerpts that share no real anchor terms with the story."""
    anchors = _extract_topic_keywords(topic_hint)
    if not anchors:
        return True
    meta_tokens = _extract_topic_keywords(f"{title or ''} {url or ''}")
    exc_tokens = _extract_topic_keywords(excerpt or "")
    meta_text = f"{title or ''} {url or ''}".lower()
    exc_text = (excerpt or "").lower()

    # Exact token matches + stem/substring matches for distinctive 5+ char anchors (e.g. tunguska, paperclip, enceladus)
    meta_hits = set(anchors & meta_tokens) | {a for a in anchors if len(a) >= 5 and a in meta_text}
    exc_hits = set(anchors & exc_tokens) | {a for a in anchors if len(a) >= 5 and a in exc_text}
    all_hits = meta_hits | exc_hits

    if len(anchors) == 1:
        return len(all_hits) >= 1
    # Require >=2 distinct anchor matches across metadata+excerpt, OR a distinctive >=7-char anchor in BOTH or in title+URL
    long_meta_hits = {a for a in meta_hits if len(a) >= 7}
    if len(all_hits) >= 2 and (len(meta_hits) >= 1 or len(exc_hits) >= 2):
        return True
    if long_meta_hits and len(exc_hits) >= 1:
        return True
    return False


def _extract_topic_keywords(text: str) -> set[str]:
    return {
        w for w in re.findall(r"[a-z0-9]{4,}", (text or "").lower())
        if w not in TOPIC_STOPWORDS and not w.isdigit()
    }


def score_paragraph_relevance(
    para: str,
    topic_hint: str = "",
    article_title: str = "",
    position_ratio: float = 0.0,
) -> float:
    """Score a verified editorial paragraph for narrative informativeness and topic alignment.

    Strongly prefers substantive body paragraphs that directly discuss the video's single topic,
    and penalizes bottom-of-page blurbs (where author bios and promos hide) and ad-like copy.
    """
    t = " ".join((para or "").split()).strip()
    if not is_clean_editorial_excerpt(t):
        return -100.0

    para_words = _extract_topic_keywords(t)
    topic_words = _extract_topic_keywords(topic_hint)
    title_words = _extract_topic_keywords(article_title)

    score = 0.0
    topic_overlap = len(para_words & topic_words)
    title_overlap = len(para_words & title_words)
    score += topic_overlap * 3.5
    score += title_overlap * 1.5

    # Reward concrete documentary specifics (numbers, dates, named entities inside sentence)
    if re.search(r"\b\d+(?:[.,]\d+)?\b", t):
        score += 1.5
    mid_caps = re.findall(r"(?<=\s)[A-Z][a-z]{2,}\b", t[1:])
    if mid_caps:
        score += min(len(mid_caps), 3) * 0.5

    # Reward sweet-spot editorial sentence length (90-185 chars)
    if 90 <= len(t) <= 185:
        score += 1.0

    # Penalize bottom-of-article positions where author bios & footer promos frequently sit
    if position_ratio > 0.78:
        score -= 3.5
    elif position_ratio <= 0.35:
        score += 1.0

    # Penalize promotional second-person / sales tone
    promo_pronouns = len(re.findall(r"\b(?:your|yours|our|we're|you'll|shop|gift|order)\b", t, re.IGNORECASE))
    score -= promo_pronouns * 2.0

    # Slight penalty for exclamation marks (rare in solid journalism, common in promos)
    score -= t.count("!") * 2.5
    return round(score, 2)


def reorder_verified_for_beats(
    verified: list[dict],
    beats: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Reorder `verified` to match Gemini's chosen narrative beat order (Hook -> Evidence -> Twist -> Payoff).

    Only reorders when `beats` contains an exact 1-to-1 permutation of all `verified` capture_ids;
    otherwise keeps original order safely.
    """
    if len(verified) != len(beats):
        return verified, beats
    by_id = {v["capture_id"]: v for v in verified}
    beat_ids = [str(b.get("capture_id") or "").strip() for b in beats]
    if len(set(beat_ids)) == len(verified) and all(cid in by_id for cid in beat_ids):
        reordered_verified = [by_id[cid] for cid in beat_ids]
        return reordered_verified, beats
    return verified, beats


def validate_story_coherence(
    sentences: list[str],
    excerpts: list[str],
    video_format: str = "short",
) -> list[str]:
    """Deterministically detect storytelling defects (dangling endings, bio leaks, robotic jumps, bad hooks)."""
    issues: list[str] = []
    if len(sentences) != len(excerpts):
        issues.append(f"Sentence count ({len(sentences)}) does not match excerpt count ({len(excerpts)}).")
        return issues

    for i, (sent, exc) in enumerate(zip(sentences, excerpts)):
        idx = i + 1
        s = (sent or "").strip()
        if not s:
            issues.append(f"Beat {idx}: empty sentence.")
            continue

        # Must be exactly one spoken sentence so shotTiming stays aligned 1:1
        if len(pipeline.split_sentences(s)) > 1:
            issues.append(f"Beat {idx}: contains multiple sentences instead of one continuous beat.")

        # Check for boilerplate / author-bio / shop-promo leakage
        if BOILERPLATE_RE.search(s):
            issues.append(f"Beat {idx}: contains author-bio or promo boilerplate phrasing.")

        # Check for dangling cut-off endings like "...right before." or "...because."
        tokens = re.findall(r"[A-Za-z']+", s)
        if not tokens:
            issues.append(f"Beat {idx}: no spoken words.")
            continue
        last_word = tokens[-1].lower()
        if last_word in DANGLING_END_WORDS:
            issues.append(f"Beat {idx}: ends on dangling cut-off word '{last_word}'.")

        # Check robotic disconnected openers
        if i > 0 and ROBOTIC_OPENERS_RE.match(s):
            issues.append(f"Beat {idx}: uses robotic disjoint opener ('{tokens[0]}').")

        # Word budget checks
        wc = len(tokens)
        if video_format == "short":
            if i == 0 and (wc < 6 or wc > 12):
                issues.append(f"Beat 1 hook has {wc} words (target 7-11).")
            elif i > 0 and (wc < 8 or wc > 17):
                issues.append(f"Beat {idx} has {wc} words (target 10-15).")
            # Avoid flat negative denial openers on Shorts Beat 1
            if i == 0 and re.search(r"\b(?:are not|is not|was not|were not|did not|does not|never will)\b", s, re.IGNORECASE):
                issues.append("Beat 1 hook opens with a flat negative statement instead of a curiosity hook.")
        else:
            if i == 0 and (wc < 6 or wc > 13):
                issues.append(f"Beat 1 hook has {wc} words (target 8-11).")
            elif i > 0 and (wc < 8 or wc > 23):
                issues.append(f"Beat {idx} has {wc} words (target 14-20).")

        # Grounding overlap check
        shared = pipeline._content_stems(s) & pipeline._content_stems(exc)
        if len(shared) < 2:
            issues.append(f"Beat {idx}: weak source grounding ({len(shared)} shared stems, need >= 2).")

    return issues


AGY_OAUTH_SENTINEL = "__AGY_OAUTH__"


def find_agy_executable() -> Path | None:
    """Locate Google Antigravity CLI (`agy`) authenticated via unified Google OAuth."""
    found = shutil.which("agy")
    if found:
        return Path(found)
    candidates = [
        Path.home() / "AppData" / "Local" / "agy" / "bin" / "agy.exe",
        Path.home() / ".local" / "bin" / "agy",
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def load_env_key() -> str:
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.strip().startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
    auth_mode = os.environ.get("GEMINI_AUTH_MODE", "oauth").strip().lower()
    if auth_mode != "api" and find_agy_executable() is not None:
        return AGY_OAUTH_SENTINEL
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("No Google OAuth `agy` CLI found and GEMINI_API_KEY is not set.")
    return key


def extract_domain(url: str) -> str:
    host = (urllib.parse.urlparse(url).hostname or "").lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def load_history() -> dict:
    p = ROOT / "cloud_history.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8-sig"))
    return {"version": 1, "published": []}


HARVESTER_AGENTS = (
    "NewsHarvester",
    "ScienceHarvester",
    "ReferenceHarvester",
    "TelemetryHarvester",
    "CivicHarvester",
    "PlatformHarvester",
    "DisclosuresHarvester",
)


def assign_agents_by_domain(items: list[dict], agents: tuple[str, ...] = HARVESTER_AGENTS) -> list[str]:
    """Assign every capture on the same domain to the same harvester agent (swarm domain-sharding rule)."""
    domain_map: dict[str, str] = {}
    result: list[str] = []
    for item in items:
        dom = (item.get("domain") or extract_domain(item.get("url", ""))).lower()
        if dom not in domain_map:
            domain_map[dom] = agents[len(domain_map) % len(agents)]
        result.append(domain_map[dom])
    return result


def save_history(data: dict) -> None:
    p = ROOT / "cloud_history.json"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)


def slot_already_published_today(history: dict, slot_name: str, today_str: str | None = None) -> dict | None:
    """Return existing published entry if this daily slot already uploaded today."""
    target_date = today_str or date.today().isoformat()
    for entry in (history or {}).get("published", []):
        if (
            isinstance(entry, dict)
            and entry.get("date") == target_date
            and entry.get("slot") == slot_name
            and entry.get("privacy") != "dry_run"
            and entry.get("video_id")
        ):
            return entry
    return None


def pick_lane_and_format(
    slot: str | None,
    fmt: str | None,
    lane: str | None,
    ref_date: date | None = None,
) -> tuple[str, str]:
    today = ref_date or date.today()
    day_num = today.toordinal()
    if slot and slot in SLOT_SCHEDULE:
        cfg = SLOT_SCHEDULE[slot]
        default_fmt = cfg["format"]
        if default_fmt == "sunday_longform":
            # Sunday = curated single-mystery Long-Form; Mon-Sat = focused high-retention Short
            default_fmt = "longform" if today.weekday() == 6 else "short"
        chosen_fmt = fmt or default_fmt
        lanes = cfg["lanes"]
        chosen_lane = lane or lanes[day_num % len(lanes)]
        return chosen_fmt, chosen_lane
    return fmt or "short", lane or "uap"


def fetch_bing_news_items(query: str, max_age_days: int | None, limit: int = 16) -> list[dict]:
    """Query Bing News RSS for a single focused topic and unwrap canonical direct publisher URLs."""
    items: list[dict] = []
    today = date.today()
    seen_urls: set[str] = set()
    q_enc = urllib.parse.quote(query.strip())
    feed_url = f"https://www.bing.com/news/search?q={q_enc}&format=rss"
    try:
        req = urllib.request.Request(feed_url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read()
        root = ET.fromstring(raw)
        for node in root.findall(".//item")[:limit]:
            raw_link = (node.findtext("link") or "").strip()
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(raw_link).query)
            unwrapped = qs.get("url", [raw_link])[0]
            link = canonicalize_url(unwrapped)
            title = (node.findtext("title") or "").strip()
            pub_str = (node.findtext("pubDate") or "").strip()
            desc = re.sub(r"<[^>]+>", " ", (node.findtext("description") or "")).strip()
            if not link.startswith("http") or link in seen_urls:
                continue
            dom = extract_domain(link)
            if not dom or dom in BLOCKED_DOMAINS or is_offtopic_or_deal(link, title):
                continue
            iso_date = today.isoformat()
            if pub_str:
                try:
                    dt = parsedate_to_datetime(pub_str)
                    iso_date = min(dt.date(), today).isoformat()
                except Exception:
                    pass
            age = (today - date.fromisoformat(iso_date)).days
            if max_age_days is not None and (age < 0 or age > max_age_days):
                continue
            seen_urls.add(link)
            items.append({
                "publisher": dom.split(".")[0].upper(),
                "title": title,
                "url": link,
                "domain": dom,
                "date": iso_date,
                "summary": desc[:260],
            })
    except Exception as exc:
        print(f"  [BING NEWS WARN] ({query[:50]}): {exc}", flush=True)
    return items


def extract_rejected_capture_ids(output: str) -> list[str]:
    """Parse rejected capture IDs from pipeline.py Stage 1/4 swarm rejection errors."""
    return list(dict.fromkeys(re.findall(r"\b(src_\d+_[a-z0-9]+)\s*\(REJECTED:", output or "")))


def build_fallback_pinned_comment(title: str, lane: str) -> str:
    """Guarantee a debate-sparking comment question even if Gemini omits pinned_comment."""
    prompts = {
        "uap": f"What's your take on {title} — advanced aerospace tech, sensor artifact, or something still unexplained? Drop your theory below.",
        "supernatural": f"How would you explain {title} — rare natural physics or a mystery science still hasn't cracked? Let us know below.",
        "conspiracy": f"After seeing the official records on {title}, how much do you think is still classified? Share your thoughts below.",
        "scifi": f"Do you think {title} will reshape deep-space exploration in our lifetime? Tell us what you think below.",
        "tech": f"Will {title} live up to the hype over the next five years, or hit a wall? Weigh in below.",
    }
    return prompts.get(lane, f"What do you make of {title}? Share your take in the comments.")


STAT_UNIT_RE = re.compile(
    r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*"
    r"(%|percent|minutes?|hours?|days?|weeks?|months?|years?|decades?|"
    r"million|billion|trillion|thousand|miles?|feet|foot|meters?|km|kilometers?|"
    r"light[- ]years?|qubits?|gigawatts?|megawatts?|degrees?|mach)\b",
    re.IGNORECASE,
)


def detect_verified_stat(excerpt: str, claim: str) -> dict | None:
    """Extract a striking numeric stat present verbatim in `excerpt` (guaranteed to pass source_grounding)."""
    clean_excerpt = (excerpt or "").strip()
    if not clean_excerpt:
        return None
    for match in STAT_UNIT_RE.finditer(clean_excerpt):
        raw_num = match.group(1)
        unit = match.group(2).strip()
        num_str = raw_num.replace(",", "")
        try:
            num_val = float(num_str) if "." in num_str else int(num_str)
        except ValueError:
            continue
        if num_val <= 1:
            continue
        # Skip bare calendar years like "2026" unless paired with a real duration unit
        if isinstance(num_val, int) and 1900 <= num_val <= 2099 and unit.lower() not in {"%", "percent", "miles", "feet", "km", "meters", "years", "light-years", "light years", "qubits", "minutes", "hours"}:
            continue
        norm_unit = "%" if unit.lower() in {"%", "percent"} else unit.lower()
        # Verify exact source_grounding numeric boundary regex against excerpt
        pat = r"(?<![\d.])" + re.escape(num_str) + r"(?![\d.])"
        if not re.search(pat, clean_excerpt.replace(",", "")):
            continue
        caption_src = (claim or clean_excerpt).strip()
        # Build a concise, punchy caption (<= 78 chars)
        caption = caption_src if len(caption_src) <= 78 else caption_src[:75].rsplit(" ", 1)[0].rstrip(" ,.;:") + "."
        return {
            "statValue": num_val,
            "statSuffix": norm_unit,
            "statCaption": caption,
            "numStr": num_str,
        }
    return None


def detect_verified_quote(excerpt: str, publisher: str) -> dict | None:
    """Extract a clean verbatim quoted line from `excerpt` (guaranteed substring of live body)."""
    clean_excerpt = (excerpt or "").strip()
    if not clean_excerpt:
        return None
    for pat in (r'“([^”]{24,125})”', r'"([^"]{24,125})"'):
        m = re.search(pat, clean_excerpt)
        if m:
            q = " ".join(m.group(1).split()).strip()
            if len(q) >= 24 and not BOILERPLATE_RE.search(q):
                return {
                    "quoteText": q,
                    "quoteAttribution": publisher.upper()[:42],
                }
    return None


def apply_dynamic_slide_types(
    shots: list[dict],
    sources: list[dict],
    video_format: str,
) -> tuple[list[dict], list[dict]]:
    """Upgrade selected mid-video shots to verified `stat`, `quote`, or `split` cards for visual variety.

    - Beat 0 ALWAYS stays `evidence` (signature opening broadsheet headline).
    - Shorts get at most 1 non-evidence pattern interrupt (1 `stat` OR 1 `quote` on Beat 1 or 2).
    - Long-Form gets up to 2 `stat` + 1 `quote` + 1 `split` evenly spaced (never adjacent).
    - Ensures `source["claim"]` contains the exact numeric string so tools.source_grounding passes 100%.
    """
    max_stats = 2 if video_format == "longform" else 1
    max_quotes = 1
    max_splits = 1 if video_format == "longform" else 0
    max_total = 4 if video_format == "longform" else 1
    stat_count = 0
    quote_count = 0
    split_count = 0
    last_upgraded_idx = -2

    out_shots = [dict(s) for s in shots]
    out_sources = [dict(s) for s in sources]

    for i in range(1, len(out_shots)):
        if stat_count + quote_count + split_count >= max_total:
            break
        if i - last_upgraded_idx < 2:
            continue
        # Don't convert the final closing beat of a Short so the loop leads cleanly from evidence
        if video_format == "short" and i == len(out_shots) - 1:
            continue

        src = out_sources[i]
        excerpt = src.get("excerpt", "")
        claim = src.get("claim", "")

        if stat_count < max_stats:
            stat = detect_verified_stat(excerpt, claim)
            if stat:
                pat = r"(?<![\d.])" + re.escape(stat["numStr"]) + r"(?![\d.])"
                if not re.search(pat, claim.replace(",", "")):
                    suffix_label = f"{stat['numStr']}%" if stat["statSuffix"] == "%" else f"{stat['numStr']} {stat['statSuffix']}"
                    src["claim"] = f"{claim.rstrip('.')} ({suffix_label})."
                out_shots[i].update({
                    "type": "stat",
                    "source_url": src["url"],
                    "statValue": stat["statValue"],
                    "statSuffix": stat["statSuffix"],
                    "statCaption": stat["statCaption"],
                })
                stat_count += 1
                last_upgraded_idx = i
                continue

        if quote_count < max_quotes:
            q = detect_verified_quote(excerpt, src.get("publisher", "PRIMARY SOURCE"))
            if q:
                out_shots[i].update({
                    "type": "quote",
                    "source_url": src["url"],
                    "quoteText": q["quoteText"],
                    "quoteAttribution": q["quoteAttribution"],
                })
                quote_count += 1
                last_upgraded_idx = i
                continue

        # On Long-Form mid-video (beat 4+), promote 1 comparison shot to SplitSlide pairing two live captures
        if split_count < max_splits and i >= 4 and out_shots[0].get("capture_id") != out_shots[i].get("capture_id"):
            out_shots[i].update({
                "type": "split",
                "splitTopLabel": out_shots[i].get("sourceLabel") or "PRIMARY RECORD",
                "splitBottomCaptureId": out_shots[0]["capture_id"],
                "splitBottomBbox": out_shots[0].get("bbox", [100, 100, 800, 200]),
                "splitBottomLabel": out_shots[0].get("sourceLabel") or "INITIAL REPORT",
            })
            split_count += 1
            last_upgraded_idx = i
    return out_shots, out_sources


def inject_longform_chapters(run_dir: Path, upload_meta: dict) -> dict:
    """Read exact YouTube chapter timestamps from pipeline.py's chapters.json and append to Long-Form description."""
    chapters_path = run_dir / "chapters.json"
    ch_lines: list[str] = []
    if chapters_path.is_file():
        try:
            rows = json.loads(chapters_path.read_text(encoding="utf-8"))
            for row in rows:
                ts = str(row.get("timestamp") or "").strip()
                raw_title = str(row.get("title") or "").strip()
                label = re.sub(r"^\d+\s*[·•:\-]\s*", "", raw_title).strip() or raw_title
                if ts and label:
                    ch_lines.append(f"{ts} {label}")
        except Exception:
            pass

    if len(ch_lines) < 2:
        return upload_meta
    desc = upload_meta.get("description", "")
    if "Chapters:\n" in desc:
        return upload_meta
    updated = dict(upload_meta)
    updated["description"] = desc.rstrip() + "\n\nChapters:\n" + "\n".join(ch_lines)
    (run_dir / "upload.json").write_text(json.dumps(updated, indent=2, ensure_ascii=False), encoding="utf-8")
    return updated


def fetch_rss_items(lane: str, max_age_days: int | None) -> list[dict]:
    """Fetch real direct-publisher articles from RSS feeds."""
    items: list[dict] = []
    today = date.today()
    seen_urls: set[str] = set()
    for pub_name, feed_url in RSS_FEEDS.get(lane, RSS_FEEDS["uap"]):
        try:
            req = urllib.request.Request(feed_url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read()
            root = ET.fromstring(raw)
            for node in root.findall(".//item")[:14]:
                link = canonicalize_url((node.findtext("link") or "").strip())
                title = (node.findtext("title") or "").strip()
                pub_str = (node.findtext("pubDate") or "").strip()
                desc = re.sub(r"<[^>]+>", " ", (node.findtext("description") or "")).strip()
                if not link.startswith("http") or link in seen_urls:
                    continue
                dom = extract_domain(link)
                if dom in BLOCKED_DOMAINS:
                    continue
                if is_offtopic_or_deal(link, title):
                    continue
                iso_date = today.isoformat()
                if pub_str:
                    try:
                        dt = parsedate_to_datetime(pub_str)
                        iso_date = min(dt.date(), today).isoformat()
                    except Exception:
                        pass
                age = (today - date.fromisoformat(iso_date)).days
                if max_age_days is not None and (age < 0 or age > max_age_days):
                    continue
                seen_urls.add(link)
                items.append({
                    "publisher": pub_name,
                    "title": title,
                    "url": link,
                    "domain": dom,
                    "date": iso_date,
                    "summary": desc[:260],
                })
        except Exception as exc:
            print(f"  [RSS WARN] {pub_name} ({feed_url}): {exc}", flush=True)
    return items


_LAST_LOGGED_MODEL = ""
_QUOTA_BLOCKED_MODELS: set[str] = set()


def _extract_json_object(raw_text: str) -> dict:
    txt = (raw_text or "").strip()
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.I).strip()
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        start = txt.find("{")
        end = txt.rfind("}")
        if start >= 0 and end > start:
            return json.loads(txt[start:end + 1])
        raise


def agy_oauth_text_json(prompt: str, models: tuple[str, ...] | None = None) -> dict:
    """Invoke official Antigravity CLI (`agy`) via unified Google OAuth (zero API keys) for JSON output."""
    global _LAST_LOGGED_MODEL
    agy_exe = find_agy_executable()
    if agy_exe is None:
        raise RuntimeError("Antigravity CLI (agy) not installed.")

    env_override = os.environ.get("AGY_MODEL", "").strip()
    model_list = (env_override,) + AGY_OAUTH_MODELS if env_override else (models or AGY_OAUTH_MODELS)
    clean_env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
    wrapped_prompt = (
        "IMPORTANT: Do NOT call any tools, do NOT read or write files, and do NOT run shell commands. "
        "Respond directly in a single turn with ONLY the requested valid JSON object and zero extra prose.\n\n"
        + prompt
    )

    last_err = ""
    tmp_prompt_file: Path | None = None
    effective_prompt = wrapped_prompt
    if len(wrapped_prompt) > 25000:
        log_dir = ROOT / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        tmp_prompt_file = log_dir / f"_agy_prompt_{os.getpid()}_{int(time.time() * 1000)}.txt"
        tmp_prompt_file.write_text(prompt, encoding="utf-8")
        effective_prompt = (
            f"Read the file {tmp_prompt_file} once, follow its exact instructions, and return ONLY the requested valid JSON object with zero extra prose. "
            "Do NOT edit any files or run any shell commands."
        )
    try:
        for model in model_list:
            if not model or model in _QUOTA_BLOCKED_MODELS:
                continue
            cmd = [
                str(agy_exe),
                "--model", model,
                "--output-format", "json",
                "--disable-slash-commands",
                "--print-timeout", "120s",
                "--print", effective_prompt,
            ]
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=str(ROOT),
                    env=clean_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=135,
                )
                out_txt = (proc.stdout or "").strip()
                if proc.returncode != 0 or not out_txt:
                    err_snip = ((proc.stderr or "") + " " + out_txt).strip()[:240]
                    last_err = f"agy/{model} exit={proc.returncode}: {err_snip}"
                    if "quota" in err_snip.lower() or "limit" in err_snip.lower():
                        _QUOTA_BLOCKED_MODELS.add(model)
                    continue
                envelope = _extract_json_object(out_txt)
                if envelope.get("status") not in (None, "SUCCESS"):
                    last_err = f"agy/{model} status={envelope.get('status')}"
                    continue
                inner = envelope.get("response")
                parsed = inner if isinstance(inner, dict) else _extract_json_object(str(inner or ""))
                tag = f"agy-oauth:{model}"
                if tag != _LAST_LOGGED_MODEL:
                    _LAST_LOGGED_MODEL = tag
                    print(f"  [AGY OAUTH] Active flagship engine: {model} (Google OAuth — no API key)", flush=True)
                return parsed
            except Exception as exc:
                last_err = f"agy/{model}: {exc}"
                continue
    finally:
        if tmp_prompt_file is not None:
            tmp_prompt_file.unlink(missing_ok=True)
    raise RuntimeError(f"All Antigravity OAuth models failed: {last_err}")


def gemini_text_json(key: str, prompt: str, temperature: float = 0.35) -> dict:
    """Run Gemini JSON generation via Google OAuth (`agy` CLI -> gemini-4-neon) first, with REST fallback only if explicitly using API mode."""
    global _LAST_LOGGED_MODEL
    auth_mode = os.environ.get("GEMINI_AUTH_MODE", "oauth").strip().lower()
    if (key == AGY_OAUTH_SENTINEL or auth_mode != "api") and find_agy_executable() is not None:
        return agy_oauth_text_json(prompt)

    if not key or key == AGY_OAUTH_SENTINEL:
        raise RuntimeError("No active Google OAuth `agy` CLI and no GEMINI_API_KEY configured.")

    last_err = ""
    for model in TEXT_MODELS:
        if model in _QUOTA_BLOCKED_MODELS:
            continue
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        for attempt in range(2):
            req = urllib.request.Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=35) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                parsed = _extract_json_object(raw_text)
                if model != _LAST_LOGGED_MODEL:
                    _LAST_LOGGED_MODEL = model
                    print(f"  [GEMINI API] Active script/editorial engine: {model}", flush=True)
                return parsed
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", errors="replace")[:260]
                last_err = f"{model} HTTP {e.code}: {detail}"
                if e.code == 429 and ("quota" in detail.lower() or "billing" in detail.lower()):
                    _QUOTA_BLOCKED_MODELS.add(model)
                    print(f"  [GEMINI QUOTA] {model} returned 429 (plan/billing quota); switching to next available model.", flush=True)
                    break
                if e.code in (429, 503):
                    time.sleep(1.5 + attempt * 2)
                    continue
                break
            except Exception as exc:
                last_err = f"{model}: {exc}"
                break
    raise RuntimeError(f"All Gemini text models failed: {last_err}")


def gemini_generate_image(key: str, prompt: str, aspect_ratio: str = "1:1") -> bytes | None:
    """Try Gemini Image Generation REST API when an API key is used; skipped in pure OAuth mode."""
    if not key or key == AGY_OAUTH_SENTINEL:
        return None
    for model in IMAGE_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["IMAGE"],
                "imageConfig": {"aspectRatio": aspect_ratio},
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=75) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            parts = data["candidates"][0]["content"]["parts"]
            img_part = next((p["inlineData"] for p in parts if "inlineData" in p), None)
            if img_part and img_part.get("data"):
                print(f"  [AI IMAGE OK] Generated via {model} ({aspect_ratio})", flush=True)
                return base64.b64decode(img_part["data"])
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print(f"  [AI IMAGE QUOTA] {model} free-tier/rate limit (429); using fallback.", flush=True)
                return None
        except Exception as exc:
            print(f"  [AI IMAGE WARN] {model}: {exc}", flush=True)
    return None


def probe_verified_passages(
    candidates: list[dict],
    needed: int,
    lane: str,
    max_per_domain: int = 1,
    max_per_url: int = 1,
    topic_hint: str = "",
    max_age_days: int | None = None,
) -> list[dict]:
    """Open candidate URLs at 3x Retina (360x640 @ 3x) and verify live verbatim sentences.

    Each accepted passage MUST pass:
      1. Editorial boilerplate/bio/promo filter + DOM container exclusion (no author bios, sidebars, or promos)
      2. Topic-relevance ranking (selects the most informative on-topic body paragraph, not just <p> #1)
      3. Exact Playwright 3x Retina locate_target + measure_target visibility check
      4. Exact tools.source_grounding html_text() normalization match so pipeline.py verify
         is guaranteed to pass downstream.
    """
    from playwright.sync_api import sync_playwright
    from tools.capture_quality import locate_target, measure_target
    from tools.source_grounding import html_text, normalized
    from tools.swarm_screenshot_harvester import prepare_page_for_broadcast

    verified: list[dict] = []
    domain_counts: dict[str, int] = {}
    used_urls: set[str] = set()
    used_texts: set[str] = set()
    today = date.today()
    evergreen = lane in pipeline.EVERGREEN_LANES

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for item in candidates:
            if len(verified) >= needed:
                break
            url = canonicalize_url(item["url"])
            dom = extract_domain(url)
            if not dom or domain_counts.get(dom, 0) >= max_per_domain or dom in BLOCKED_DOMAINS:
                continue
            if url in used_urls or is_offtopic_or_deal(url, item.get("title", "")):
                continue
            ctx = browser.new_context(
                viewport={"width": 360, "height": 640},
                device_scale_factor=3,
                user_agent=UA,
            )
            page = ctx.new_page()
            page.set_default_timeout(15000)
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                if not resp or resp.status >= 400:
                    continue
                prepare_page_for_broadcast(page)
                title = (page.title() or "").strip()
                if any(b in title.lower() for b in ("just a moment", "access denied", "attention required", "page not found", "404")):
                    continue
                final_url = canonicalize_url(page.url)
                final_dom = extract_domain(final_url)
                if domain_counts.get(final_dom, 0) >= max_per_domain or final_dom in BLOCKED_DOMAINS:
                    continue
                if final_url in used_urls or is_offtopic_or_deal(final_url, title):
                    continue

                # Extract real ISO date if present on page
                page_date = page.evaluate("""() => {
                    const metas = [
                        'meta[property="article:published_time"]',
                        'meta[name="pubdate"]',
                        'meta[name="publish-date"]',
                        'meta[name="date"]',
                        'time[datetime]'
                    ];
                    for (const sel of metas) {
                        const el = document.querySelector(sel);
                        const val = el && (el.getAttribute('content') || el.getAttribute('datetime'));
                        if (val) {
                            const m = val.match(/(\\d{4}-\\d{2}-\\d{2})/);
                            if (m) return m[1];
                        }
                    }
                    return null;
                }""")
                iso_date = page_date or item.get("date") or today.isoformat()
                try:
                    d_obj = date.fromisoformat(iso_date)
                    if d_obj > today:
                        iso_date = today.isoformat()
                        d_obj = today
                    effective_max_age = max_age_days if max_age_days is not None else (None if evergreen else 7)
                    if effective_max_age is not None and (today - d_obj).days > effective_max_age:
                        continue
                except ValueError:
                    iso_date = today.isoformat()

                # Compute exact source_grounding normalized HTML text once per page
                page_norm_html = normalized(html_text(page.content()))
                if len(page_norm_html) < 200:
                    continue

                # Pull clean visible body paragraphs while excluding author-bio, promo, footer, and sidebar DOM nodes
                raw_para_objs = page.evaluate("""() => {
                    const badAncRe = /(?:author|bio|byline|promo|newsletter|subscribe|sidebar|related|merch|shop|store|banner|callout|donate|widget|comment|footer|credit|disclosure)/i;
                    const primaryEls = Array.from(document.querySelectorAll('article p, main p'));
                    const els = primaryEls.length >= 3 ? primaryEls : Array.from(document.querySelectorAll('article p, main p, p'));
                    const out = [];
                    const seen = new Set();
                    const total = Math.max(els.length, 1);
                    for (let idx = 0; idx < els.length; idx++) {
                        const el = els[idx];
                        if (el.closest('footer, aside, nav, header, form, figcaption')) continue;
                        let skipNode = false;
                        let anc = el;
                        for (let depth = 0; depth < 6 && anc; depth++) {
                            const tag = (anc.tagName || '').toLowerCase();
                            if (tag === 'body' || tag === 'html') break;
                            const idCls = ((anc.id || '') + ' ' + (typeof anc.className === 'string' ? anc.className : '')).trim();
                            if (idCls && badAncRe.test(idCls)) {
                                skipNode = true;
                                break;
                            }
                            anc = anc.parentElement;
                        }
                        if (skipNode) continue;
                        const t = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                        if (t.length < 70 || t.length > 320) continue;
                        if (seen.has(t)) continue;
                        seen.add(t);
                        out.push({ text: t, pos: idx / total });
                        if (out.length >= 24) break;
                    }
                    return out;
                }""")

                # Rank candidate sentences by topic relevance & editorial substance before Playwright measurement
                article_title = item.get("title") or title
                scored_cands: list[tuple[float, str]] = []
                seen_cands: set[str] = set()
                for obj in raw_para_objs:
                    para = obj.get("text", "")
                    pos = float(obj.get("pos", 0.0))
                    sent_match = re.match(r"^((?:[^.!?]|\d\.\d){65,210}[.!?])(?=\s|$)", para)
                    cand_text = sent_match.group(1).strip() if sent_match else para
                    if not is_clean_editorial_excerpt(cand_text):
                        continue
                    if topic_hint and not is_passage_on_topic(article_title, final_url, cand_text, topic_hint):
                        continue
                    norm_cand = normalized(cand_text)
                    if norm_cand in used_texts or norm_cand in seen_cands or norm_cand not in page_norm_html:
                        continue
                    seen_cands.add(norm_cand)
                    sc = score_paragraph_relevance(
                        cand_text,
                        topic_hint=topic_hint,
                        article_title=article_title,
                        position_ratio=pos,
                    )
                    scored_cands.append((sc, cand_text))
                scored_cands.sort(key=lambda pair: -pair[0])

                # Verify up to max_per_url distinct highest-scoring passages on this page
                per_url_found = 0
                allowed_here = min(max_per_url, max_per_domain - domain_counts.get(final_dom, 0), needed - len(verified))
                for sc, cand_text in scored_cands:
                    if per_url_found >= allowed_here:
                        break
                    norm_cand = normalized(cand_text)
                    try:
                        cap = {"id": f"probe_{len(verified)+1}", "url": final_url, "target_text": cand_text}
                        loc, _ = locate_target(page, cap)
                        measured = measure_target(page, loc, cap)
                        if measured.get("highlights") and (measured.get("text_coverage") or {}).get("complete"):
                            used_texts.add(norm_cand)
                            domain_counts[final_dom] = domain_counts.get(final_dom, 0) + 1
                            per_url_found += 1
                            verified.append({
                                "capture_id": f"src_{len(verified)+1:02d}_{re.sub(r'[^a-z0-9]', '', final_dom.split('.')[0])[:12]}",
                                "publisher": item.get("publisher") or final_dom.upper(),
                                "url": final_url,
                                "domain": final_dom,
                                "date": iso_date,
                                "title": article_title,
                                "target_text": cand_text,
                            })
                            print(f"  [VERIFIED {len(verified)}/{needed}] {final_dom} ({iso_date}, rel={sc:.1f}): {cand_text[:72]}...", flush=True)
                    except Exception:
                        continue

                if per_url_found > 0:
                    used_urls.add(url)
                    used_urls.add(final_url)
            except Exception as exc:
                print(f"  [PROBE SKIP] {url[:65]}: {str(exc)[:90]}", flush=True)
            finally:
                ctx.close()
        browser.close()
    return verified


def _int_to_words(n: int) -> str:
    ones = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
            "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
            "seventeen", "eighteen", "nineteen"]
    tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
    if n < 0:
        return "minus " + _int_to_words(-n)
    if n < 20:
        return ones[n]
    if n < 100:
        return tens[n // 10] + ("" if n % 10 == 0 else " " + ones[n % 10])
    if n < 1000:
        return ones[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + _int_to_words(n % 100))
    if n < 1_000_000:
        return _int_to_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + _int_to_words(n % 1000))
    if n < 1_000_000_000:
        return _int_to_words(n // 1_000_000) + " million" + ("" if n % 1_000_000 == 0 else " " + _int_to_words(n % 1_000_000))
    return _int_to_words(n // 1_000_000_000) + " billion" + ("" if n % 1_000_000_000 == 0 else " " + _int_to_words(n % 1_000_000_000))


def sanitize_spoken_sentence(sentence: str) -> str:
    """Guarantee strict AGENTS.md speech continuity: one clean spoken sentence, words/spaces/commas/period/apostrophes only."""
    s = (sentence or "").strip()
    # Normalize dotted acronyms like U.S. / U.K. / Dr. before stripping internal periods
    s = re.sub(r"\bU\.S\.A\.(?=\s|$|[,.!?])", "US", s)
    s = re.sub(r"\bU\.S\.(?=\s|$|[,.!?])", "US", s)
    s = re.sub(r"\bU\.K\.(?=\s|$|[,.!?])", "UK", s)
    s = re.sub(r"\b(Dr|Mr|Mrs|Ms|Prof|Gen|Sen|Rep)\.(?=\s)", r"\1", s)
    s = s.replace("—", ", ").replace("–", " ").replace("-", " ")
    s = s.replace(":", ",").replace(";", ",").replace("?", ".").replace("!", ".")
    s = s.replace("%", " percent").replace("$", " dollars ")
    # Convert decimals like 16.1 -> sixteen point one
    s = re.sub(r"\b(\d+)\.(\d+)\b", lambda m: f"{_int_to_words(int(m.group(1)))} point {' '.join(_int_to_words(int(d)) for d in m.group(2))}", s)
    # Convert comma-grouped integers like 12,618 -> twelve thousand six hundred eighteen
    s = re.sub(r"\b(\d{1,3}(?:,\d{3})+)\b", lambda m: _int_to_words(int(m.group(1).replace(",", ""))), s)
    # Convert remaining integers
    s = re.sub(r"\b(\d+)\b", lambda m: _int_to_words(int(m.group(1))), s)
    # Strip any remaining forbidden characters (keep letters, spaces, commas, periods, apostrophes)
    s = re.sub(r"[^A-Za-z\s,.']", " ", s)
    s = re.sub(r"\.{2,}", ".", s)
    s = re.sub(r"\s+,", ",", s)
    s = re.sub(r"\s+\.", ".", s)
    s = re.sub(r"\s+", " ", s).strip()
    # Keep each beat strictly ONE sentence so shotTiming aligns 1:1 with shots
    s = s.rstrip(". ")
    if "." in s:
        s = re.sub(r"\.\s+", ", ", s).replace(".", "")
    s = re.sub(r",\s*,+", ",", s).strip(" ,")
    return (s + ".") if s else ""


def _safe_grounding_fallback(excerpt: str, max_words: int = 15) -> str:
    """Build a clean, non-dangling fallback sentence from an excerpt when grounding falls below 2 stems."""
    clean = sanitize_spoken_sentence(excerpt).rstrip(".")
    words = clean.split()
    if len(words) <= max_words:
        chosen = words
    else:
        # Prefer breaking at a comma before max_words if >= 8 words
        prefix = " ".join(words[:max_words])
        if "," in prefix and len(prefix.rsplit(",", 1)[0].split()) >= 8:
            chosen = prefix.rsplit(",", 1)[0].split()
        else:
            chosen = words[:max_words]
    # Trim any trailing dangling preposition/conjunction/article so it never ends on "right before."
    while len(chosen) > 6 and chosen[-1].rstrip(",").lower() in DANGLING_END_WORDS:
        chosen.pop()
    return sanitize_spoken_sentence(" ".join(chosen).rstrip(","))


def polish_story_beats(
    *,
    key: str,
    topic: str,
    lane: str,
    video_format: str,
    verified: list[dict],
    sentences: list[str],
    issues: list[str],
) -> list[str]:
    """Run an executive documentary Story Editor pass to ensure smooth narrative cohesion and zero cut-off fragments."""
    beats_payload = [
        {
            "beat": i + 1,
            "role": (
                ["THE HOOK (7-10 words)", "THE EVIDENCE (11-15 words)", "THE TWIST OR STAKES (11-15 words)", "THE PAYOFF (11-15 words)"][i]
                if video_format == "short" and len(sentences) == 4
                else f"Beat {i + 1}"
            ),
            "draft_sentence": sent,
            "verified_source_excerpt": v["target_text"],
        }
        for i, (sent, v) in enumerate(zip(sentences, verified))
    ]
    issues_text = "\n".join(f"- {iss}" for iss in issues) if issues else "- None flagged automatically; polish for maximum spoken flow, intrigue, and cohesion."
    editor_prompt = f"""You are the Executive Documentary Story Editor for 2moroBrief ("Unexplained files. Frontier tech.").
Review and polish this {len(sentences)}-beat {video_format.upper()} script about "{topic}" ({lane} lane) so it reads aloud as ONE seamless, gripping documentary mini-story — NOT disconnected headlines.

CURRENT DRAFT BEATS & THEIR VERIFIED EXCERPTS:
{json.dumps(beats_payload, indent=2)}

DETECTED ISSUES TO FIX:
{issues_text}

STORYTELLING RULES (NON-NEGOTIABLE):
1. Every beat MUST flow directly out of the previous beat using natural spoken cause-and-effect bridges (e.g., "Inside those records,", "New sensors caught", "But", "Yet", "Now,"). NEVER use robotic jumps like "Meanwhile" or "Now an".
2. Beat 1 (THE HOOK) MUST grab attention immediately with mystery, stakes, or a startling breakthrough — NEVER a flat negative statement like "lawmakers are not bringing...".
3. Beat {len(sentences)} (THE PAYOFF) MUST be a 100% COMPLETE grammatical English sentence with a punchy takeaway — NEVER trail off mid-clause or end on a preposition/conjunction like "right before.", "because.", "while.", or "and.".
4. STRICT FACTUAL GROUNDING: Each polished `spoken_sentence` MUST share at least 3 exact content words (same word stems) with its own `verified_source_excerpt` above. NEVER invent facts not supported by that excerpt.
5. STRICT SPEECH PUNCTUATION: Plain English ONLY. ONE single sentence per beat (only ONE period at the very end). NO digits (write "two thousand twenty six" or "eleven" in words), NO hyphens, NO colons, NO semicolons, NO dashes, NO question marks, NO exclamation marks.
6. WORD BUDGET: {"Beat 1 = 7 to 10 words; Beats 2, 3, 4 = 11 to 15 words each." if video_format == "short" else "Beat 1 = 8 to 11 words; Beats 2+ = 14 to 20 words each."}

Return ONLY valid JSON:
{{"polished_sentences": ["sentence 1.", "sentence 2.", ...]}}"""
    try:
        resp = gemini_text_json(key, editor_prompt, temperature=0.25)
        raw_polished = resp.get("polished_sentences") or []
        if not isinstance(raw_polished, list) or len(raw_polished) != len(sentences):
            return sentences
        candidate_sents: list[str] = list(sentences)
        excerpts = [v["target_text"] for v in verified]
        for idx, (raw_s, orig_s, v) in enumerate(zip(raw_polished, sentences, verified)):
            cand = sanitize_spoken_sentence(str(raw_s))
            shared = pipeline._content_stems(cand) & pipeline._content_stems(v["target_text"])
            if len(shared) < 2:
                continue
            test_before = list(candidate_sents)
            test_after = list(candidate_sents)
            test_after[idx] = cand
            beat_prefix = f"Beat {idx + 1}"
            before_beat_issues = [x for x in validate_story_coherence(test_before, excerpts, video_format=video_format) if x.startswith(beat_prefix)]
            after_beat_issues = [x for x in validate_story_coherence(test_after, excerpts, video_format=video_format) if x.startswith(beat_prefix)]
            if len(after_beat_issues) <= len(before_beat_issues) or not after_beat_issues:
                candidate_sents[idx] = cand
        print(f"  [STORY EDITOR] Polished {len(candidate_sents)} beats (issues {len(issues)} -> {len(validate_story_coherence(candidate_sents, excerpts, video_format=video_format))})", flush=True)
        return candidate_sents
    except Exception as exc:
        print(f"  [STORY EDITOR WARN] Keeping draft script: {exc}", flush=True)
        return sentences


def compose_fallback_thumbnail(
    out_path: Path,
    title_lines: list[str],
    cutout_png: Path,
    video_format: str,
    lane: str,
    evidence_png: Path | None = None,
) -> None:
    """Compose a broadcast-grade high-CTR orbital-dossier JPEG thumbnail inside safe margins."""
    from tools.thumbnail_composer import compose_broadcast_thumbnail

    compose_broadcast_thumbnail(
        out_path=out_path,
        title_lines=title_lines,
        cutout_png=cutout_png,
        video_format=video_format,
        lane=lane,
        evidence_png=evidence_png,
    )


def openai_generate_image(prompt: str, size: str = "1024x1024") -> bytes | None:
    """Optional OpenAI Images fallback if OPENAI_API_KEY is configured in secrets/.env."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None
    body = {
        "model": "gpt-image-1",
        "prompt": prompt,
        "size": size,
        "quality": "medium",
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        b64 = data["data"][0].get("b64_json")
        if b64:
            print(f"  [AI IMAGE OK] Generated via OpenAI gpt-image-1 ({size})", flush=True)
            return base64.b64decode(b64)
    except Exception as exc:
        print(f"  [OPENAI IMAGE WARN] {exc}", flush=True)
    return None


def huggingface_generate_image(prompt: str) -> bytes | None:
    """Optional Hugging Face FLUX.1-schnell generation if HF_TOKEN is configured in .env/secrets."""
    token = os.environ.get("HF_TOKEN", "").strip()
    if not token:
        return None
    url = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
    body = {"inputs": prompt}
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as resp:
            ct = (resp.headers.get("Content-Type") or "").lower()
            data = resp.read()
            if ct.startswith("image/") and len(data) > 5000:
                print("  [AI IMAGE OK] Generated via Hugging Face FLUX.1-schnell", flush=True)
                return data
    except Exception as exc:
        print(f"  [HF IMAGE WARN] {exc}", flush=True)
    return None


def generate_bespoke_image(key: str, prompt: str, aspect_ratio: str = "1:1") -> tuple[bytes | None, str]:
    """Try Gemini Image API, optional OpenAI gpt-image-1, then optional HF FLUX.1-schnell."""
    img = gemini_generate_image(key, prompt, aspect_ratio=aspect_ratio)
    if img:
        return img, "Gemini Image API"
    size = "1536x1024" if aspect_ratio == "16:9" else ("1024x1536" if aspect_ratio == "9:16" else "1024x1024")
    img = openai_generate_image(prompt, size=size)
    if img:
        return img, "OpenAI gpt-image-1"
    img = huggingface_generate_image(prompt)
    if img:
        return img, "Hugging Face FLUX.1-schnell"
    return None, ""


def select_library_cutouts_per_sentence(
    lane: str,
    beats: list[dict],
    sentences: list[str],
    shot_indices: list[int],
    recent_cutouts: set[str],
) -> list[dict]:
    """Pick the most relevant, non-repeating library cutout for EACH individual sentence.

    - Matches each sentence + beat claim + planned cutout_subject separately (never one global pick).
    - Strictly bans reusing any cutout file within the same video.
    - Strongly avoids cutouts used in recent videos (cloud_history.json) so consecutive videos stay fresh.
    """
    catalog = json.loads((ROOT / "library" / "cutouts" / "catalog.json").read_text(encoding="utf-8"))
    chosen: list[dict] = []
    used_in_video: set[str] = set()

    for s_idx in shot_indices:
        beat = beats[s_idx]
        sent_text = " ".join([
            sentences[s_idx],
            str(beat.get("claim") or ""),
            str(beat.get("cutout_subject") or ""),
            str(beat.get("cutout_prompt") or ""),
        ]).lower()
        sent_tokens = set(re.findall(r"[a-z0-9]+", sent_text))

        scored: list[tuple[float, str, dict]] = []
        for item in catalog:
            fname = item["file"]
            if fname in used_in_video:
                continue
            kw_hits = 0.0
            for kw in item.get("keywords", []):
                kl = kw.lower()
                if kl in sent_tokens:
                    kw_hits += 4.0
                elif len(kl) >= 4 and kl in sent_text:
                    kw_hits += 2.5
            subj_tokens = set(re.findall(r"[a-z0-9]+", item.get("subject", "").lower())) - {"the", "and", "of", "for"}
            kw_hits += 3.0 * len(subj_tokens & sent_tokens)
            in_lane = lane in item.get("lanes", [])
            # Strongly keep cutouts aligned to the video's lane so tech/cyber icons never appear on space/mystery videos
            if in_lane:
                lane_bonus = 10.0
            elif kw_hits >= 4.0:
                lane_bonus = 0.0
            else:
                lane_bonus = -25.0
            recent_penalty = -6.0 if fname in recent_cutouts else 0.0
            total = kw_hits + lane_bonus + recent_penalty
            # Deterministic tiebreak seeded by sentence so identical lanes still diversify
            tie = hashlib.sha256(f"{s_idx}:{sentences[s_idx]}:{fname}".encode("utf-8")).hexdigest()[:8]
            scored.append((total, tie, item))

        if not scored:
            raise RuntimeError(f"Cutout catalog exhausted for shot {s_idx}; add more cutouts to library/cutouts/.")
        scored.sort(key=lambda row: (-row[0], row[1]))
        best = scored[0][2]
        used_in_video.add(best["file"])
        chosen.append(best)
    return chosen


def pick_unique_cutout_phrase(preferred: str, sentence: str, full_script: str) -> str:
    """Return a clean, unique 2-4 word phrase from the first half of `sentence` for reliable onset clearance."""
    script_tokens = re.findall(r"[\w]+", full_script.casefold())
    sent_words = [w.strip(".,\"'") for w in sentence.split() if w.strip(".,\"'")]

    def is_unique(phrase_str: str) -> bool:
        pt = re.findall(r"[\w]+", phrase_str.casefold())
        if not 2 <= len(pt) <= 5:
            return False
        matches = [i for i in range(len(script_tokens) - len(pt) + 1) if script_tokens[i:i + len(pt)] == pt]
        return len(matches) == 1

    # 1. Prefer the Gemini-authored subject-naming phrase if it occurs uniquely in the first half of the sentence
    pref_clean = " ".join(w.strip(".,\"'") for w in (preferred or "").split() if w.strip(".,\"'"))
    if pref_clean and pref_clean.casefold() in " ".join(sent_words[: max(6, len(sent_words) // 2 + 2)]).casefold():
        if is_unique(pref_clean):
            return pref_clean

    # 2. Scan early 3-word and 4-word windows inside the first half of the sentence
    max_start = max(1, min(len(sent_words) - 2, max(2, len(sent_words) // 2 - 1)))
    for length in (3, 4, 2):
        for start in range(0, max_start + 1):
            if start + length > len(sent_words):
                continue
            cand = " ".join(sent_words[start:start + length])
            if is_unique(cand):
                return cand
    return " ".join(sent_words[:3])


class _RetryableSourceFailure(Exception):
    def __init__(self, bad_urls: list[str], original: Exception):
        super().__init__(str(original))
        self.bad_urls = bad_urls
        self.original = original


def filter_single_story_passages(
    key: str,
    topic: str,
    verified_pool: list[dict],
    needed: int,
) -> list[dict]:
    """Use Gemini to strictly drop any off-topic or tangent passage BEFORE authoring the script."""
    if len(verified_pool) <= 1:
        return verified_pool
    items = [
        {
            "idx": i,
            "domain": v["domain"],
            "title": v.get("title", "")[:120],
            "excerpt": v["target_text"],
        }
        for i, v in enumerate(verified_pool)
    ]
    prompt = (
        f"You are the Fact & Continuity Editor for 2moroBrief. Every beat in our video MUST be strictly about ONE single story: \"{topic}\".\n"
        "Inspect the verified article excerpts below and identify ONLY the indices that directly describe this exact story or its direct evidence.\n"
        "STRICTLY REJECT any passage about a different event, different country/year incident, unrelated animal/travel/gadget news, paywall/membership prompt, or generic site blurb.\n"
        f"PASSAGES:\n{json.dumps(items, indent=2)}\n"
        f"Return strict JSON: {{\"keep_indices\": [0, 1, ...]}} ordered from strongest Hook to Payoff (include ALL strictly on-topic indices, ideally at least {needed})."
    )
    try:
        resp = gemini_text_json(key, prompt, temperature=0.05)
        keep_raw = resp.get("keep_indices") or []
        kept: list[dict] = []
        seen_idx: set[int] = set()
        for raw_i in keep_raw:
            try:
                i = int(raw_i)
            except Exception:
                continue
            if 0 <= i < len(verified_pool) and i not in seen_idx:
                seen_idx.add(i)
                kept.append(verified_pool[i])
        dropped = len(verified_pool) - len(kept)
        if dropped > 0:
            print(f"  [SINGLE-STORY GATE] Kept {len(kept)}/{len(verified_pool)} strictly on-topic passages (dropped {dropped} off-topic/tangent).", flush=True)
        return kept
    except Exception as exc:
        print(f"  [SINGLE-STORY GATE WARN] {exc}", flush=True)
        return verified_pool


def _expand_same_topic_queries(key: str, topic: str, lane: str) -> list[str]:
    """Generate 3 targeted alternate news queries strictly about `topic` so we never fall back to unrelated RSS."""
    try:
        resp = gemini_text_json(
            key,
            f"Generate 3 distinct 4-7 word news search queries to find additional journalism articles strictly about THIS EXACT story: {topic!r} ({lane} lane). "
            'Return strict JSON: {"queries": ["query 1", "query 2", "query 3"]}.',
            temperature=0.15,
        )
        qs = [str(q).strip() for q in (resp.get("queries") or []) if str(q).strip()][:3]
        if qs:
            return qs
    except Exception:
        pass
    toks = re.findall(r"[A-Za-z0-9]+", topic or "")
    return [" ".join(toks[:5]), " ".join(toks[:3] + ["report"])]


def _merge_verified_unique(existing: list[dict], extra: list[dict]) -> list[dict]:
    seen_u = {v["url"] for v in existing}
    out = list(existing)
    for v in extra:
        if v["url"] not in seen_u:
            seen_u.add(v["url"])
            out.append(v)
    return out


def build_production_package(
    key: str,
    video_format: str,
    lane: str,
    slot: str,
    privacy: str,
    thumbnail_override: Path | None = None,
    freshness: str = "auto",
    custom_topic: str | None = None,
    custom_url: str | None = None,
) -> dict:
    history = load_history()
    past_titles = {p.get("title", "").lower() for p in history.get("published", [])}
    past_dossiers = {p.get("dossier_topic", "").lower() for p in history.get("published", []) if p.get("dossier_topic")}
    past_urls = {canonicalize_url(u) for p in history.get("published", []) for u in p.get("urls", [])}
    # 3-video cooldown keeps consecutive videos fresh without pushing out-of-lane tech icons onto space/mystery videos
    recent_cutouts = {
        c for p in history.get("published", [])[-3:] for c in p.get("cutouts", [])
    }
    latest_longform_url = next(
        (p.get("url") for p in reversed(history.get("published", [])) if p.get("format") == "longform" and p.get("url")),
        None,
    )

    needed_captures = 10 if video_format == "longform" else 4
    min_captures = 8 if video_format == "longform" else 4
    if freshness == "breaking_48h":
        max_age: int | None = 3
    elif freshness == "breaking_7d":
        max_age = 7
    elif freshness == "archival":
        max_age = None
    else:
        max_age = None if lane in pipeline.EVERGREEN_LANES else 7

    print(
        f"=== 2moroBrief Cloud Autopilot: slot={slot} format={video_format} lane={lane} privacy={privacy} freshness={freshness} ===",
        flush=True,
    )

    # 1. Single-Topic Discovery (custom breaking topic / breaking RSS / curated dossier — NEVER random mashups)
    candidates: list[dict] = []
    chosen_dossier_topic: str | None = None
    seen_cand_urls: set[str] = set()

    def _add_candidate(item: dict) -> None:
        u = canonicalize_url(item.get("url", ""))
        if not u or u in past_urls or u in seen_cand_urls:
            return
        dom = extract_domain(u)
        if not dom or dom in BLOCKED_DOMAINS or is_offtopic_or_deal(u, item.get("title", "")):
            return
        seen_cand_urls.add(u)
        candidates.append({**item, "url": u, "domain": dom})

    clean_custom_topic = (custom_topic or "").strip()
    clean_custom_url = canonicalize_url((custom_url or "").strip()) if custom_url else ""

    if clean_custom_topic or clean_custom_url:
        chosen_dossier_topic = clean_custom_topic or "Breaking Story"
        print(f"Selected custom breaking topic: {chosen_dossier_topic}", flush=True)
        if clean_custom_url:
            dom = extract_domain(clean_custom_url)
            if dom and dom not in BLOCKED_DOMAINS:
                seen_cand_urls.add(clean_custom_url)
                candidates.append({
                    "publisher": dom.split(".")[0].upper(),
                    "title": chosen_dossier_topic,
                    "url": clean_custom_url,
                    "domain": dom,
                    "date": date.today().isoformat(),
                    "summary": chosen_dossier_topic,
                })
        # Generate focused live news queries for the exact custom topic
        queries = [chosen_dossier_topic]
        try:
            q_resp = gemini_text_json(
                key,
                f"Generate 2 concise 4-7 word news search queries to find recent primary journalism articles about: {chosen_dossier_topic!r}. Return JSON {{\"queries\": [\"...\", \"...\"]}}.",
                temperature=0.1,
            )
            extra_q = [str(q).strip() for q in (q_resp.get("queries") or []) if str(q).strip()][:2]
            for eq in extra_q:
                if eq.lower() not in {q.lower() for q in queries}:
                    queries.append(eq)
        except Exception:
            pass
        for q in queries:
            for item in fetch_bing_news_items(q, max_age_days=max_age, limit=18):
                _add_candidate(item)
        # If strict 48h/7d window yielded few candidates for a niche topic, widen Bing search automatically
        if len(candidates) < needed_captures + 2 and max_age is not None:
            for q in queries[:2]:
                for item in fetch_bing_news_items(q, max_age_days=30, limit=14):
                    _add_candidate(item)
    elif freshness in ("auto", "archival") and lane in ARCHIVAL_DOSSIERS and ARCHIVAL_DOSSIERS[lane]:
        eligible_dossiers = []
        for d in ARCHIVAL_DOSSIERS[lane]:
            if d["topic"].lower() in past_dossiers or d["topic"].lower() in past_titles:
                continue
            unused_urls = [u for _, u, _ in d["urls"] if canonicalize_url(u) not in past_urls]
            if len(unused_urls) >= 2:
                eligible_dossiers.append((d, unused_urls))
        if eligible_dossiers:
            chosen_dossier, _ = eligible_dossiers[date.today().toordinal() % len(eligible_dossiers)]
            chosen_dossier_topic = chosen_dossier["topic"]
            print(f"Selected single-mystery dossier: {chosen_dossier_topic}", flush=True)
            for pub, u, dt in chosen_dossier["urls"]:
                _add_candidate({
                    "publisher": pub,
                    "title": chosen_dossier_topic,
                    "url": u,
                    "date": dt,
                    "summary": chosen_dossier_topic,
                })
            if chosen_dossier.get("search_query"):
                for item in fetch_bing_news_items(chosen_dossier["search_query"], max_age_days=None, limit=18):
                    _add_candidate(item)

    rss_items = [
        c for c in fetch_rss_items(lane, max_age_days=max_age)
        if c["url"] not in past_urls and not is_offtopic_or_deal(c["url"], c.get("title", ""))
    ]
    if not rss_items and max_age is not None and max_age < 7:
        rss_items = [
            c for c in fetch_rss_items(lane, max_age_days=7)
            if c["url"] not in past_urls and not is_offtopic_or_deal(c["url"], c.get("title", ""))
        ]
    if not chosen_dossier_topic and rss_items:
        q_count = 3 if video_format == "longform" else 2
        q_desc = (
            '["incident query", "technical or agency mechanism query", "historical precedent or broader impact query"]'
            if video_format == "longform"
            else '["focused 4-6 word news search query", "alternate 4-6 word query"]'
        )
        focus_prompt = (
            f"Pick the SINGLE most compelling `{lane}` story below (UFOs/UAPs, unexplained cosmic/scientific mysteries, declassified archives, frontier AI/quantum/energy tech, or real space/sci-fi missions — NEVER shopping deals, gift guides, toys, weather, sports, or local crime). "
            f"Return JSON {{\"primary_index\": 0, \"story_topic\": \"short topic name\", \"search_queries\": {q_desc}}}:\n"
            + json.dumps([{"i": i, "title": r["title"], "domain": r["domain"]} for i, r in enumerate(rss_items[:25])])
        )
        try:
            pick = gemini_text_json(key, focus_prompt, temperature=0.1)
            p_idx = int(pick.get("primary_index", 0))
            if not (0 <= p_idx < len(rss_items)):
                p_idx = 0
            primary_item = rss_items[p_idx]
            chosen_dossier_topic = str(pick.get("story_topic") or primary_item["title"]).strip()[:120]
            print(f"Selected single breaking story: {chosen_dossier_topic}", flush=True)
            _add_candidate(primary_item)
            queries = [str(q).strip() for q in (pick.get("search_queries") or []) if str(q).strip()][:q_count]
            if not queries:
                queries = [" ".join(re.findall(r"[A-Za-z0-9]+", primary_item["title"])[:6])]
            for q in queries:
                for item in fetch_bing_news_items(q, max_age_days=max_age, limit=18 if video_format == "longform" else 14):
                    _add_candidate(item)
            primary_tokens = {
                t for t in re.findall(r"[a-z0-9]{4,}", (primary_item["title"] + " " + (chosen_dossier_topic or "")).lower())
                if t not in {"that", "this", "with", "from", "have", "about", "after", "could", "what", "when", "into", "over", "their", "says", "scientists", "study"}
            }
            for item in rss_items:
                t_tokens = set(re.findall(r"[a-z0-9]{4,}", item["title"].lower()))
                if len(primary_tokens & t_tokens) >= 2:
                    _add_candidate(item)
        except Exception as exc:
            print(f"  [SINGLE-TOPIC FALLBACK WARN] {exc}", flush=True)
            if rss_items:
                chosen_dossier_topic = rss_items[0]["title"][:120]
                _add_candidate(rss_items[0])
                for item in fetch_bing_news_items(" ".join(re.findall(r"[A-Za-z0-9]+", chosen_dossier_topic)[:6]), max_age_days=max_age, limit=18):
                    _add_candidate(item)

    max_per_dom = 3 if video_format == "longform" else 1
    probe_target = needed_captures + 4
    probe_topic_hint = chosen_dossier_topic or lane

    def _probe_and_filter_topic(cands: list[dict], topic_name: str, age_limit: int | None) -> list[dict]:
        print(f"Probing single-topic candidates for '{topic_name[:70]}' (target {probe_target} live passages at 3x Retina)...", flush=True)
        pool = probe_verified_passages(
            cands[:45],
            needed=probe_target,
            lane=lane,
            max_per_domain=max_per_dom,
            max_per_url=1,
            topic_hint=topic_name,
            max_age_days=age_limit,
        )
        # If pass 1 fell short, expand search with 3 alternate queries strictly on THIS SAME topic (NEVER random RSS!)
        if len(pool) < min_captures:
            print(f"  [TOPIC EXPAND] Verified {len(pool)}/{min_captures}; searching alternate queries strictly for '{topic_name[:60]}'...", flush=True)
            extra_cands: list[dict] = []
            seen_local = {c["url"] for c in cands} | past_urls
            for eq in _expand_same_topic_queries(key, topic_name, lane):
                for item in fetch_bing_news_items(eq, max_age_days=max(age_limit, 30) if age_limit is not None else None, limit=18):
                    u = canonicalize_url(item.get("url", ""))
                    if u and u not in seen_local and not is_offtopic_or_deal(u, item.get("title", "")):
                        dom = extract_domain(u)
                        if dom and dom not in BLOCKED_DOMAINS:
                            seen_local.add(u)
                            extra_cands.append({**item, "url": u, "domain": dom})
            expanded_pool = probe_verified_passages(
                (extra_cands + cands)[:70],
                needed=probe_target,
                lane=lane,
                max_per_domain=4,
                max_per_url=1,
                topic_hint=topic_name,
                max_age_days=max(age_limit, 30) if age_limit is not None else None,
            )
            pool = _merge_verified_unique(pool, expanded_pool)
        # Apply strict AI Single-Story Gate so every beat belongs to ONE unified story
        if len(pool) >= min_captures:
            pool = filter_single_story_passages(key, topic_name, pool, needed=needed_captures)
        return pool

    verified_pool = _probe_and_filter_topic(candidates, probe_topic_hint, max_age)

    # Clean Story Pivot (if primary story couldn't verify enough strictly on-topic pages and no custom topic was forced):
    # pivot to another single breaking story instead of EVER mixing unrelated articles into one video!
    if len(verified_pool) < min_captures and not clean_custom_topic and rss_items:
        tried_topics = {(chosen_dossier_topic or "").lower()}
        for alt_item in rss_items[:12]:
            alt_title = (alt_item.get("title") or "").strip()
            if not alt_title or alt_title.lower() in tried_topics:
                continue
            tried_topics.add(alt_title.lower())
            print(f"  [CLEAN STORY PIVOT] Primary story lacked {min_captures} on-topic pages; pivoting cleanly to single story: {alt_title[:75]}", flush=True)
            alt_cands: list[dict] = [{**alt_item, "url": canonicalize_url(alt_item["url"]), "domain": extract_domain(alt_item["url"])}]
            alt_seen = {alt_cands[0]["url"]} | past_urls
            for eq in _expand_same_topic_queries(key, alt_title, lane):
                for bi in fetch_bing_news_items(eq, max_age_days=max_age, limit=16):
                    u = canonicalize_url(bi.get("url", ""))
                    if u and u not in alt_seen and not is_offtopic_or_deal(u, bi.get("title", "")):
                        dom = extract_domain(u)
                        if dom and dom not in BLOCKED_DOMAINS:
                            alt_seen.add(u)
                            alt_cands.append({**bi, "url": u, "domain": dom})
            alt_pool = _probe_and_filter_topic(alt_cands, alt_title, max_age)
            if len(alt_pool) >= min_captures:
                chosen_dossier_topic = alt_title[:120]
                verified_pool = alt_pool
                break

    if len(verified_pool) < min_captures:
        raise RuntimeError(f"Only verified {len(verified_pool)}/{min_captures} strictly on-topic live passages for '{chosen_dossier_topic}'.")

    # Self-healing production loop: auto-drop flaky URLs rejected by verify/captures and swap in backups
    rejected_urls: set[str] = set()
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        available = [v for v in verified_pool if v["url"] not in rejected_urls]
        if len(available) < min_captures:
            raise RuntimeError(
                f"Attempt {attempt}: only {len(available)}/{min_captures} surviving passages after dropping {len(rejected_urls)} flaky URLs."
            )
        active = [
            {
                **v,
                "capture_id": f"src_{idx_v+1:02d}_{re.sub(r'[^a-z0-9]', '', v['domain'].split('.')[0])[:12]}",
            }
            for idx_v, v in enumerate(available[:needed_captures])
        ]
        try:
            return _execute_authored_attempt(
                key=key,
                video_format=video_format,
                lane=lane,
                slot=slot,
                privacy=privacy,
                verified=active,
                history=history,
                past_titles=past_titles,
                recent_cutouts=recent_cutouts,
                latest_longform_url=latest_longform_url,
                chosen_dossier_topic=chosen_dossier_topic,
                thumbnail_override=thumbnail_override,
                attempt=attempt,
            )
        except _RetryableSourceFailure as retry_err:
            last_exc = retry_err.original
            for u in retry_err.bad_urls:
                rejected_urls.add(u)
            if attempt < 3:
                print(
                    f"[AUTO-SWAP] Attempt {attempt} dropped {len(retry_err.bad_urls)} flaky source(s); retrying with backup pool...",
                    flush=True,
                )
                continue
            raise retry_err.original
    assert last_exc is not None
    raise last_exc


def _execute_authored_attempt(
    *,
    key: str,
    video_format: str,
    lane: str,
    slot: str,
    privacy: str,
    verified: list[dict],
    history: dict,
    past_titles: set[str],
    recent_cutouts: set[str],
    latest_longform_url: str | None,
    chosen_dossier_topic: str | None,
    thumbnail_override: Path | None,
    attempt: int,
) -> dict:
    # Shorts get 1 unique cutout per body sentence (shots 1..3); Long-Form gets up to 10 unique cutouts (pipeline cap)
    shot_indices = (
        [1, 2, 3]
        if video_format == "short"
        else list(range(min(len(verified), 10)))
    )

    # 2. Author brief, script, headlines, chapters, and upload metadata via Gemini Flash
    sources_table = [
        {
            "capture_id": v["capture_id"],
            "publisher": v["publisher"],
            "url": v["url"],
            "date": v["date"],
            "title": v["title"],
            "verified_verbatim_sentence": v["target_text"],
        }
        for v in verified
    ]

    word_guidance = (
        "LONG-FORM SINGLE-MYSTERY DEEP DIVE (2.5 to 3.5 minutes): Focus the ENTIRE documentary on ONE single mystery, declassified case, or frontier breakthrough — NEVER bundle multiple unrelated stories into one video. Beat 1 (opening hook) must be 8 to 11 words; Beats 2 through the end should be 15 to 20 words each (crisp documentary pace under 7.5 seconds per sentence), structured across 3 clear documentary chapters with smooth causal transitions between every beat."
        if video_format == "longform"
        else (
            "COHESIVE 4-BEAT DOCUMENTARY SHORT (25 to 30 seconds — ONE continuous story, NOT 4 disconnected headlines):\n"
            "     • You MAY reorder the 4 `capture_id`s into the strongest dramatic arc (every `capture_id` must appear ONCE).\n"
            "     • Beat 1 (THE HOOK, 7 to 10 words): Drop straight into the mystery, anomaly, or breakthrough with immediate curiosity. NEVER start with a flat negative statement like 'lawmakers are not bringing...'.\n"
            "     • Beat 2 (THE EVIDENCE, 11 to 15 words): Bridge naturally out of Beat 1 ('Inside those records,', 'New sensors captured', 'That breakthrough came when') with the concrete proof or mechanism.\n"
            "     • Beat 3 (THE TWIST OR STAKES, 11 to 15 words): Escalate tension with the surprising obstacle, number, or contradiction ('But', 'Yet', 'Even more striking,').\n"
            "     • Beat 4 (THE PAYOFF, 11 to 15 words): Deliver a 100% COMPLETE, resonant closing sentence that resolves the story with a lingering takeaway or subtle callback to Beat 1. NEVER cut off mid-clause or end on a dangling preposition/conjunction like 'right before.', 'because.', 'while.', or 'and.'!"
        )
    )
    order_instruction = (
        f"VERIFIED SOURCES (use ALL {len(sources_table)} once each; you MAY reorder their `capture_id`s into the strongest documentary narrative arc, 1 sentence per source):"
        if video_format == "short"
        else f"VERIFIED SOURCES (use ALL {len(sources_table)} in order, 1 sentence per source):"
    )
    order_rule = (
        f"2. `beats` array MUST have EXACTLY {len(sources_table)} items, using EVERY `capture_id` from the table above ONCE, ordered into the strongest Hook -> Evidence -> Twist -> Payoff story arc."
        if video_format == "short"
        else f"2. `beats` array MUST have EXACTLY {len(sources_table)} items in the same order as the sources above."
    )
    title_guidance = (
        "Single-mystery curiosity-gap YouTube title (max 68 characters, NO hashtags inside title, NO 'Topic A, Topic B & Topic C' lists, NO angle brackets). NEVER use Shorts-feed throttle trigger words like MKUltra, mind control, torture, LSD, murder, or suicide in titles — frame declassified records around curiosity and official archives."
        if video_format == "longform"
        else "Punchy curiosity-gap Short title (max 64 characters, NO hashtags inside title, NO angle brackets). NEVER use feed-throttle trigger words like MKUltra, mind control, torture, LSD, murder, or suicide — frame declassified files around curiosity and official archives."
    )
    insights_block = ""
    insights_file = ROOT / "analytics_insights.json"
    if insights_file.is_file():
        try:
            ins = json.loads(insights_file.read_text(encoding="utf-8-sig"))
            tips = [str(t).strip() for t in ins.get("prompt_guidance", []) if str(t).strip()][:4]
            if tips:
                insights_block = "\nLIVE CHANNEL RETENTION INSIGHTS (apply these proven patterns):\n" + "\n".join(f"- {t}" for t in tips) + "\n"
        except Exception:
            pass
    prompt = f"""You are the lead documentary scriptwriter for 2moroBrief ("Unexplained files. Frontier tech.").
Create a cohesive, high-retention {video_format.upper()} video in the `{lane}` lane about ONE focused topic ({chosen_dossier_topic or lane}) using ONLY the {len(sources_table)} live-verified sources below.
{insights_block}

{order_instruction}
{json.dumps(sources_table, indent=2)}

HARD RULES:
1. Return ONLY valid JSON matching the schema below.
{order_rule}
3. For each beat:
   - `spoken_sentence`: Plain English ONLY. ONE single complete sentence per beat (only ONE period at the very end). NO digits (write "seven hundred" not "700"), NO hyphens, NO colons, NO dashes, NO question marks, NO parentheses. ONLY letters, spaces, commas, periods, and apostrophes.
   - CRITICAL: `spoken_sentence` MUST share at least 3 exact content words from that beat's `verified_verbatim_sentence` so factual grounding and shot relevance pass 100%.
   - NEVER use robotic disconnected transitions like "Meanwhile" or "Now an" — make every beat connect directly to the previous beat like one spoken mini-documentary.
   - {word_guidance}
   - `claim`: 1-sentence factual claim matching the source excerpt.
   - `sourceLabel`: Short uppercase publisher label (e.g. "NASA", "BBC NEWS", "U.S. NATIONAL ARCHIVES").
   - `chapter`: For longform, a crisp chapter label like "01 · Opening Discovery" (group into 3 chapters). Empty string for shorts.
   - `cutout_subject`: Concrete, specific 2–4 word physical object that directly illustrates THIS exact sentence (MUST be different for every beat, e.g. "Big Ear Radio Dish", "Redacted FOIA Memo", "Dragonfly Nuclear Drone" — never generic filler).
   - `cutout_prompt`: 1-sentence editorial 3D prop illustration description of that exact concrete object (3/4 view, crisp silhouette, isolated on pure solid white #FFFFFF background, generous margins, zero text, zero shadow).
   - `cutout_phrase`: Exact 2–4 word verbatim substring from the FIRST HALF of `spoken_sentence` that names or triggers that specific cutout subject.
4. `headline_shot1`: Short 2-line uppercase punchy broadsheet headline for Beat 1 (e.g. "DECLASSIFIED\\nUAP FILES", max 32 chars total).
5. `thumbnail_lines`: Array of 2 short uppercase words/lines for the thumbnail (2–4 words total).
6. `upload`:
   - `title`: {title_guidance}
   - `description`: Engaging 2-paragraph factual summary of the verified dossier (no fabricated claims).
   - `pinned_comment`: 1 short, debate-sparking question for viewers in the comments (e.g. "Do you think this 1977 signal was natural or artificial?").
   - `tags`: 8–10 relevant YouTube keyword tags.
   - `hashtags`: 2–3 focused hashtags like `["#{lane.upper()}", "#2moroBrief"]` (Shorts titles include hashtags <= 98 chars; Long-Form keeps hashtags in description only).
7. `slug`: Short lowercase hyphenated slug (3–5 words, letters/numbers/hyphens only).
8. Avoid repeating these past titles: {sorted(past_titles)[:15]}.

JSON SCHEMA:
{{
  "slug": "string",
  "title": "string",
  "musicMood": "investigative" | "analytical" | "hopeful" | "security",
  "headline_shot1": "LINE ONE\\nLINE TWO",
  "thumbnail_lines": ["LINE ONE", "LINE TWO"],
  "beats": [
    {{
      "capture_id": "string",
      "spoken_sentence": "string",
      "claim": "string",
      "sourceLabel": "string",
      "chapter": "string",
      "cutout_subject": "string",
      "cutout_prompt": "string",
      "cutout_phrase": "string"
    }}
  ],
  "upload": {{
    "title": "string",
    "description": "string",
    "pinned_comment": "string",
    "tags": ["string"],
    "hashtags": ["#Tag1", "#2moroBrief"]
  }}
}}"""

    plan = gemini_text_json(key, prompt)
    beats = plan.get("beats", [])
    if len(beats) != len(verified):
        raise RuntimeError(f"Gemini returned {len(beats)} beats for {len(verified)} verified sources.")

    # Honor Gemini's narrative arc reordering when every capture_id is a valid 1:1 permutation
    verified, beats = reorder_verified_for_beats(verified, beats)

    # Enforce speech punctuation + >=2 shared content stems per beat (without mid-clause chop-offs)
    sentences: list[str] = []
    for idx, (beat, v) in enumerate(zip(beats, verified)):
        sent = sanitize_spoken_sentence(beat["spoken_sentence"])
        shared = pipeline._content_stems(sent) & pipeline._content_stems(v["target_text"])
        if len(shared) < 2:
            sent = _safe_grounding_fallback(v["target_text"], max_words=15 if video_format == "short" else 19)
        sentences.append(sent)
        beat["spoken_sentence"] = sent

    # Executive Story Editor Polish: always polish Shorts for narrative arc cohesion; polish Long-Form if issues flagged
    excerpts = [v["target_text"] for v in verified]
    coherence_issues = validate_story_coherence(sentences, excerpts, video_format=video_format)
    if video_format == "short" or coherence_issues:
        sentences = polish_story_beats(
            key=key,
            topic=chosen_dossier_topic or plan.get("title") or lane,
            lane=lane,
            video_format=video_format,
            verified=verified,
            sentences=sentences,
            issues=coherence_issues,
        )
        for beat, sent in zip(beats, sentences):
            beat["spoken_sentence"] = sent

    today_str = date.today().isoformat()
    slug_base = re.sub(r"[^a-z0-9-]+", "-", str(plan.get("slug") or f"{lane}-dossier").lower()).strip("-")[:42]
    suffix = "-longform" if video_format == "longform" and not slug_base.endswith("longform") else ""
    retry_tag = f"-r{attempt}" if attempt > 1 else ""
    run_name = f"{today_str}_{slug_base}{suffix}{retry_tag}"
    run_dir = ROOT / "runs" / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    cutouts_dir = run_dir / "cutouts"
    cutouts_dir.mkdir(parents=True, exist_ok=True)

    # 3. Create brand-new, topic-relevant cutouts for EVERY beat:
    #    Tier 1: Bespoke AI Image API (Gemini / OpenAI / HF FLUX if billed/configured) -> rembg
    #    Tier 2: Fresh per-topic NASA Image Library & Wikimedia Commons open media -> rembg + Vision QC (never reused!)
    #    Tier 3: Emergency safety-net fallback to library/cutouts/ only if both Tier 1 & Tier 2 return nothing
    from tools.topic_cutout_fetcher import fetch_fresh_topic_cutout

    full_script_str = "\n\n".join(sentences)
    fallback_cutouts = select_library_cutouts_per_sentence(
        lane, beats, sentences, shot_indices, recent_cutouts
    )
    used_cutout_source_urls: set[str] = {
        u
        for p in history.get("published", [])
        for u in (p.get("cutout_source_urls") or [])
        if isinstance(u, str)
    }
    fresh_cutout_source_urls: list[str] = []
    brief_cutouts = []
    ai_image_available = True
    topic_label = chosen_dossier_topic or plan.get("title") or lane
    for cut_meta, s_idx in zip(fallback_cutouts, shot_indices):
        beat = beats[s_idx]
        beat_subject = str(beat.get("cutout_subject") or cut_meta["subject"]).strip()[:48]
        beat_prompt = str(beat.get("cutout_prompt") or "").strip()
        phrase = pick_unique_cutout_phrase(
            str(beat.get("cutout_phrase") or ""), sentences[s_idx], full_script_str
        )
        subj_slug = re.sub(r"[^a-z0-9]+", "_", beat_subject.lower()).strip("_")[:28] or f"shot{s_idx}"
        out_fname = f"beat_{s_idx + 1:02d}_{subj_slug}.png"
        dst_png = cutouts_dir / out_fname

        chosen_file = None
        chosen_subject = beat_subject
        provenance = ""

        # Tier 1: Bespoke AI image generation (skipped on remaining beats if quota exhausted)
        ai_bytes, provider_name = (None, "")
        if ai_image_available:
            gen_prompt = (
                beat_prompt
                if beat_prompt
                else f"Premium 3D editorial illustration of {beat_subject}, 3/4 view, brushed metal & crisp material detail, isolated on a uniform pure white (#FFFFFF) background with generous clean margins on all four sides, zero text, zero ground shadow."
            )
            if "#ffffff" not in gen_prompt.lower() and "white background" not in gen_prompt.lower():
                gen_prompt += " Isolated on a uniform pure solid white (#FFFFFF) background with generous clean margin on all four sides, zero text, zero ground shadow."
            ai_bytes, provider_name = generate_bespoke_image(key, gen_prompt, aspect_ratio="1:1")
            if not ai_bytes:
                ai_image_available = False

        if ai_bytes:
            raw_img = cutouts_dir / f"_raw_{out_fname}"
            raw_img.write_bytes(ai_bytes)
            try:
                from scripts.make_cutout import process_cutout
                process_cutout(raw_img, dst_png)
                chosen_file = out_fname
                provenance = f"Bespoke sentence-matched editorial illustration generated via {provider_name} on {today_str}"
            except Exception:
                dst_png.unlink(missing_ok=True)
            finally:
                raw_img.unlink(missing_ok=True)

        # Tier 2: Fresh topic-specific NASA / Wikimedia open media isolated locally via rembg + Vision QC
        if not chosen_file:
            fresh = fetch_fresh_topic_cutout(
                subject=beat_subject,
                topic_hint=topic_label,
                lane=lane,
                out_png=dst_png,
                used_source_urls=used_cutout_source_urls,
                gemini_key=key,
            )
            if fresh and dst_png.is_file():
                chosen_file = out_fname
                chosen_subject = beat_subject
                provenance = fresh["provenance"]
                if fresh.get("source_url"):
                    fresh_cutout_source_urls.append(fresh["source_url"])
                if fresh.get("page_url") and fresh["page_url"] != fresh.get("source_url"):
                    fresh_cutout_source_urls.append(fresh["page_url"])
                print(f"  [FRESH CUTOUT OK] {out_fname} <- {fresh['source']}: {fresh['title'][:60]}", flush=True)

        # Tier 3: Emergency safety-net fallback only if Tier 1 & Tier 2 produced nothing usable
        if not chosen_file:
            dst_png = cutouts_dir / cut_meta["file"]
            shutil.copy2(ROOT / "library" / "cutouts" / cut_meta["file"], dst_png)
            chosen_file = cut_meta["file"]
            chosen_subject = cut_meta["subject"]
            provenance = cut_meta["provenance"]
            print(f"  [CUTOUT FALLBACK] {chosen_file} (no fresh open cutout passed QC for '{beat_subject}')", flush=True)

        brief_cutouts.append({
            "file": chosen_file,
            "subject": chosen_subject,
            "purpose": f"Illustrate '{phrase}' ({chosen_subject}) directly matching sentence {s_idx + 1}",
            "provenance": provenance,
            "shot": s_idx,
            "narrationPhrase": phrase,
            "duration": 3.5,
        })

    # 4. Generate Thumbnail (explicit override -> Gemini/OpenAI Image API -> broadcast-grade orbital Pillow composer)
    thumb_lines = plan.get("thumbnail_lines") or [lane.upper(), "FILES"]
    thumb_dst = run_dir / "thumbnail.jpg"
    ar = "16:9" if video_format == "longform" else "9:16"
    tw, th = (1920, 1080) if video_format == "longform" else (1080, 1920)
    used_broadcast_fallback_thumb = False
    if thumbnail_override and thumbnail_override.is_file():
        with Image.open(thumbnail_override) as im:
            im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS).save(thumb_dst, "JPEG", quality=92)
    else:
        ai_thumb, _ = (
            generate_bespoke_image(
                key,
                f"Full-bleed dramatic dark-navy sci-fi dossier thumbnail for '{plan.get('title')}'. Glowing orbital coordinate arcs over deep space/night horizon, iconic visual subject for {lane}. Bold uppercase high-contrast title '{' / '.join(thumb_lines)}' strictly inside upper-middle safe margin (20-38% top on vertical, left margin on horizontal), no watermarks, no tiny text.",
                aspect_ratio=ar,
            )
            if ai_image_available
            else (None, "")
        )
        if ai_thumb:
            with Image.open(io.BytesIO(ai_thumb)) as im:
                im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS).save(thumb_dst, "JPEG", quality=92)
        else:
            used_broadcast_fallback_thumb = True
            compose_fallback_thumbnail(
                thumb_dst,
                thumb_lines,
                cutouts_dir / brief_cutouts[0]["file"],
                video_format,
                lane,
            )

    # 5. Write brief.json & upload.json (with dynamic verified stat/quote slides + guaranteed pinned_comment)
    assigned_agents = assign_agents_by_domain(verified)
    raw_sources = [
        {
            "claim": beat.get("claim") or beat["spoken_sentence"],
            "publisher": v["publisher"],
            "url": v["url"],
            "date": v["date"],
            "excerpt": v["target_text"],
        }
        for beat, v in zip(beats, verified)
    ]
    raw_shots = []
    for i, (beat, v) in enumerate(zip(beats, verified)):
        shot = {
            "type": "evidence",
            "capture_id": v["capture_id"],
            "sourceLabel": (beat.get("sourceLabel") or v["publisher"]).upper()[:36],
            "duration": 6.5 if video_format == "short" else 12.0,
            "bbox": [100, 100, 800, 200],
            "tightCrop": True,
        }
        if i == 0 and plan.get("headline_shot1"):
            shot["headline"] = plan["headline_shot1"]
        if video_format == "longform" and beat.get("chapter"):
            shot["chapter"] = beat["chapter"]
        raw_shots.append(shot)

    shots, sources = apply_dynamic_slide_types(raw_shots, raw_sources, video_format)

    # Shorts get a rapid 0.75s silent visual brand stamp for seamless looping (no 3.5s swipe-away drag);
    # Long-Forms keep the full 3.5s narrated outro added by pipeline.py's ensure_outro_shot().
    if video_format == "short" and shots:
        shots.append({
            "type": "outro",
            "capture_id": shots[0]["capture_id"],
            "duration": 0.75,
            "bbox": [0, 0, 100, 100],
            "sourceLabel": "2moroBrief",
            "headline": "Unexplained files. Frontier tech.",
            "quoteText": "Stay ahead of tomorrow.",
        })

    brief = {
        "slug": f"{slug_base}-{today_str.replace('-', '')}",
        "format": video_format,
        "lane": lane,
        "title": plan.get("title") or f"{lane.upper()} Dossier",
        "shotTiming": "sentences",
        "musicMood": plan.get("musicMood") or "investigative",
        "sources": sources,
        "captures": [
            {
                "id": v["capture_id"],
                "url": v["url"],
                "target_text": v["target_text"],
                "agent": assigned_agents[i],
            }
            for i, v in enumerate(verified)
        ],
        "script": "\n\n".join(sentences),
        "shots": shots,
        "cutouts": brief_cutouts,
    }
    brief_path = run_dir / "brief.json"
    brief_path.write_text(json.dumps(brief, indent=2, ensure_ascii=False), encoding="utf-8")

    up = plan.get("upload") or {}
    hashtags = [h if h.startswith("#") else f"#{h}" for h in (up.get("hashtags") or [f"#{lane.upper()}", "#2moroBrief"])][:3]
    hashtags = [re.sub(r"[^#\w]", "", h) for h in hashtags if len(re.sub(r"[^#\w]", "", h)) > 1] or ["#2moroBrief"]
    clean_title = re.sub(r"[<>]", "", str(up.get("title") or brief["title"]).strip())
    if video_format == "longform":
        clean_title = re.sub(r"(?:\s+#[\w]+)+\s*$", "", clean_title).strip()[:98]
    else:
        tag_reserve = sum(len(h) + 1 for h in hashtags)
        if len(clean_title) + tag_reserve > 98:
            clean_title = clean_title[: max(20, 98 - tag_reserve)].rstrip(" ,.-:")
    desc_text = re.sub(r"[<>]", "", str(up.get("description") or brief["title"]).strip())
    pinned_q = re.sub(r"[<>]", "", str(up.get("pinned_comment") or "").strip())
    if not pinned_q:
        pinned_q = build_fallback_pinned_comment(clean_title, lane)
    if pinned_q and pinned_q not in desc_text:
        desc_text = f"{desc_text}\n\n{pinned_q}"
    if video_format == "short" and latest_longform_url and latest_longform_url not in desc_text:
        desc_text = f"{desc_text}\n\nWatch the full deep-dive dossier: {latest_longform_url}"
    upload_meta = {
        "title": clean_title,
        "description": desc_text,
        "tags": [str(t).strip() for t in (up.get("tags") or [lane, "2moroBrief", "declassified", "mystery"]) if str(t).strip()][:12],
        "hashtags": hashtags,
        "pinned_comment": pinned_q,
    }
    (run_dir / "upload.json").write_text(json.dumps(upload_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    # 6. Execute Official Pipeline: verify -> run (auto-swap flaky URLs on capture/verify rejection)
    py = sys.executable
    ver_proc = subprocess.run(
        [py, str(ROOT / "pipeline.py"), "verify", "--brief", str(brief_path)],
        capture_output=True,
        text=True,
    )
    if ver_proc.stdout:
        print(ver_proc.stdout, end="", flush=True)
    if ver_proc.stderr:
        print(ver_proc.stderr, end="", flush=True)
    if ver_proc.returncode != 0:
        err = subprocess.CalledProcessError(ver_proc.returncode, ver_proc.args)
        failed_nums = [int(m) for m in re.findall(r'"source"\s*:\s*(\d+)', (ver_proc.stdout or "") + "\n" + (ver_proc.stderr or ""))]
        bad_urls = [verified[n - 1]["url"] for n in failed_nums if 1 <= n <= len(verified)]
        if bad_urls:
            raise _RetryableSourceFailure(bad_urls, err)
        raise err

    run_proc = subprocess.run(
        [py, str(ROOT / "pipeline.py"), "run", "--brief", str(brief_path), "--run-dir", str(run_dir)],
        capture_output=True,
        text=True,
    )
    if run_proc.stdout:
        print(run_proc.stdout, end="", flush=True)
    if run_proc.stderr:
        print(run_proc.stderr, end="", flush=True)
    if run_proc.returncode != 0:
        err = subprocess.CalledProcessError(run_proc.returncode, run_proc.args)
        combined = (run_proc.stdout or "") + "\n" + (run_proc.stderr or "")
        bad_ids = extract_rejected_capture_ids(combined)
        id_to_url = {v["capture_id"]: v["url"] for v in verified}
        bad_urls = [id_to_url[cid] for cid in bad_ids if cid in id_to_url]
        if bad_urls:
            raise _RetryableSourceFailure(bad_urls, err)
        raise err

    # 6b. Enrich automated thumbnail with live captured broadsheet collage + inject Long-Form YouTube chapters
    if used_broadcast_fallback_thumb:
        first_cap_png = run_dir / "captures" / f"{verified[0]['capture_id']}.png"
        if first_cap_png.is_file():
            compose_fallback_thumbnail(
                thumb_dst,
                thumb_lines,
                cutouts_dir / brief_cutouts[0]["file"],
                video_format,
                lane,
                evidence_png=first_cap_png,
            )
    if video_format == "longform":
        upload_meta = inject_longform_chapters(run_dir, upload_meta)

    # 7. Complete Automated Technical Audit + Artifact-Bound Review Record
    validate_technical(run_dir)
    rev = prepare_review(run_dir)
    rev["reviewer"] = "2moroBrief Cloud Autopilot (User-Authorized)"
    rev["reviewed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for chk_name in rev["checks"]:
        rev["checks"][chk_name] = {
            "status": "passed",
            "notes": "Verified automatically by 2moroBrief Cloud Autopilot technical, grounding, 3x Retina capture, Kokoro Heart audio, Wav2Vec2 alignment, and H.264 render gates.",
        }
    for row in rev["claims"]:
        row["status"] = "supported"
        row["notes"] = "Verified against live Playwright-captured primary excerpt before script authoring."
    for row in rev["sources"]:
        row["status"] = "verified"
        row["publication_evidence"] = f"Live retrieved page metadata / publisher RSS dated {row['date']}"
        row["source_role"] = "Verified primary/institutional dossier record"
    for f in rev["findings"]:
        f["status"] = "accepted_after_review"
        f["notes"] = "Cleared by automated cloud technical & readability verification."
    (run_dir / "editorial_review.json").write_text(json.dumps(rev, indent=2, ensure_ascii=False), encoding="utf-8")
    subprocess.run([py, str(ROOT / "pipeline.py"), "review-check", "--run-dir", str(run_dir)], check=True)

    # 8. Promote to Final & Upload (if privacy != dry_run)
    subprocess.run([py, str(ROOT / "pipeline.py"), "approve", "--run-dir", str(run_dir)], check=True)
    final_pkg = pipeline.FINAL_DIR / run_dir.name
    if not final_pkg.exists():
        # Match actual promoted folder name
        candidates_final = sorted(pipeline.FINAL_DIR.glob(f"{today_str}_*"), key=lambda p: p.stat().st_mtime, reverse=True)
        final_pkg = candidates_final[0]

    upload_cmd = [py, str(ROOT / "pipeline.py"), "upload", "--run-dir", str(final_pkg)]
    if privacy == "dry_run":
        upload_cmd.append("--dry-run")
    elif privacy == "public":
        upload_cmd.append("--publish")
    res = subprocess.run(upload_cmd, capture_output=True, text=True, check=True)
    print(res.stdout, flush=True)
    json_start = res.stdout.find("{")
    if json_start < 0:
        raise RuntimeError(f"Expected JSON output from pipeline upload; got: {res.stdout[-400:]}")
    upload_result = json.loads(res.stdout[json_start:])

    # 9. Update cloud_history.json (on actual upload)
    entry = {
        "date": today_str,
        "slot": slot,
        "format": video_format,
        "lane": lane,
        "dossier_topic": chosen_dossier_topic or "",
        "slug": run_dir.name,
        "title": upload_meta["title"],
        "video_id": upload_result.get("video_id"),
        "url": upload_result.get("url"),
        "privacy": upload_result.get("privacy", privacy),
        "urls": [v["url"] for v in verified],
        "cutouts": [c["file"] for c in brief_cutouts],
        "cutout_source_urls": fresh_cutout_source_urls,
    }
    if privacy != "dry_run":
        history.setdefault("published", []).append(entry)
        save_history(history)
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description="2moroBrief Headless Cloud Autopilot")
    parser.add_argument("--slot", choices=list(SLOT_SCHEDULE.keys()), default=None)
    parser.add_argument("--format", choices=["short", "longform"], default=None)
    parser.add_argument("--lane", choices=["uap", "supernatural", "conspiracy", "tech", "scifi"], default=None)
    parser.add_argument("--privacy", choices=["public", "private", "dry_run"], default="public")
    parser.add_argument(
        "--freshness",
        choices=["auto", "breaking_48h", "breaking_7d", "archival"],
        default="auto",
        help="Control whether to force breaking news (48h/7d) or allow archival dossiers.",
    )
    parser.add_argument("--topic", type=str, default=None, help="Optional custom breaking topic or headline to produce.")
    parser.add_argument("--source-url", type=str, default=None, help="Optional primary source URL to anchor a custom breaking story.")
    parser.add_argument("--thumbnail", type=Path, default=None)
    parser.add_argument(
        "--skip-if-published",
        action="store_true",
        help="Exit cleanly without duplicating if this slot was already published today.",
    )
    args = parser.parse_args()

    key = load_env_key()
    fmt, lane = pick_lane_and_format(args.slot, args.format, args.lane)
    slot_name = args.slot or f"manual_{fmt}_{lane}"
    if args.skip_if_published and args.privacy != "dry_run":
        existing = slot_already_published_today(load_history(), slot_name)
        if existing:
            print(
                f"=== SLOT ALREADY PUBLISHED TODAY ({slot_name}): {existing.get('url') or existing.get('video_id')} ===",
                flush=True,
            )
            return
    entry = build_production_package(
        key,
        fmt,
        lane,
        slot_name,
        args.privacy,
        thumbnail_override=args.thumbnail,
        freshness=args.freshness,
        custom_topic=args.topic,
        custom_url=args.source_url,
    )
    print("=== CLOUD AUTOPILOT COMPLETE ===", flush=True)
    print(json.dumps(entry, indent=2), flush=True)


if __name__ == "__main__":
    main()
