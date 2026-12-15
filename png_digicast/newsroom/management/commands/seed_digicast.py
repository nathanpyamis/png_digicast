"""
Populate the portal with sample categories, Lae/Morobe stories, Tech & ICT blog
posts, a live broadcast with updates, and placeholder ad slots.

    python manage.py seed_digicast           # add sample content (safe to re-run)
    python manage.py seed_digicast --reset   # wipe newsroom content first
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from newsroom.models import AdBanner, Article, Category, LiveBroadcast, LiveUpdate

# (name, slug, display_order, description, show_in_nav)
CATEGORIES = [
    ("Lae & Morobe", "lae-morobe", 1, "Breaking news and community reporting from Lae city and Morobe's nine districts.", True),
    ("PNG National", "png-national", 2, "Government, policy and stories that matter to every Papua New Guinean.", True),
    ("Starlink & ICT", "starlink-ict", 3, "Satellite internet, networks and connectivity news from across PNG.", True),
    ("Solar Power", "solar-power", 4, "Off-grid energy, solar backup and power reliability for homes, schools and clinics.", True),
    ("Tech & ICT Blog", "tech-ict-blog", 5, "Practical guides on Starlink, solar, networks and digital tools for PNG.", True),
    ("Business", "business", 6, "Trade, logistics, agriculture and SMEs driving PNG's economy.", True),
    ("Sports & Culture", "sports-culture", 7, "Sports, culture, church and youth events — with live coverage and replays.", True),
    ("Education", "education", 8, "Schools, universities, training and the people shaping learning in PNG.", False),
]

# Earlier versions of the seed used these slugs; they are renamed in place so
# existing stories keep their category.
CATEGORY_RENAMES = {
    "lae-business": "business",
    "community-events": "sports-culture",
}


def p(*paragraphs):
    return "\n".join(f"<p>{text}</p>" for text in paragraphs)


ARTICLES = [
    {
        "title": "Morobe Provincial Administration Pushes Rural Digital Connectivity Across Markham and Huon Gulf",
        "category": "lae-morobe",
        "province": "MOROBE",
        "kicker": "Breaking • Lae City",
        "summary": "New satellite internet and solar power deployments are bridging communication gaps for remote schools, aid posts, and district stations outside Lae city.",
        "image_caption": "Field engineers testing high-speed satellite links in Morobe Province. (Photo: PNG Digicast Media)",
        "is_breaking": True,
        "is_featured_lead": True,
        "hours_ago": 1,
        "body": p(
            "The Morobe Provincial Administration has begun rolling out satellite internet and solar power kits to schools, aid posts and district stations in Markham and Huon Gulf, in a push to connect communities that have relied on patchy mobile coverage for years.",
            "Officers told PNG Digicast Media the first sites were chosen because they serve the largest populations without reliable data. Each site receives a satellite terminal, a weatherproof router and a solar array with lithium battery storage so the link stays up when diesel runs short.",
        )
        + "<h2>Why connectivity matters for services</h2>"
        + p(
            "Health workers at rural aid posts say a working connection means they can send monthly reports on time, call ahead for patient transfers to Angau Memorial Hospital, and receive updated treatment guidelines without travelling to Lae.",
            "Head teachers in Markham described the change as immediate: online learning materials, staff payroll queries and examination registrations can now be handled at the school instead of during a day-long trip to town.",
        )
        + "<blockquote>“When the line works, our teachers stop being cut off from the rest of the country,” one head teacher said.</blockquote>"
        + p(
            "The administration says the next phase will extend to more stations in Huon Gulf before the end of the first quarter, with training for local staff to look after the equipment.",
            "PNG Digicast Media will continue to follow the rollout and report on how the new links are being used on the ground.",
        ),
    },
    {
        "title": "Lae Port Logistics Operators Upgrade Fleet Tracking Ahead of 2027 Trade Surge",
        "category": "business",
        "province": "MOROBE",
        "kicker": "Lae Business",
        "summary": "Local transport firms along the Highlands Highway are adopting real-time GPS and wireless telemetry systems to improve cargo security.",
        "hours_ago": 3,
        "body": p(
            "Transport and logistics companies operating out of the Port of Lae are investing in real-time GPS tracking and wireless telemetry for their truck fleets, as operators prepare for higher cargo volumes in 2027.",
            "Managers say the systems let dispatchers see where every truck is along the Highlands Highway, receive alerts for unscheduled stops, and monitor fuel use — information that previously relied on phone calls to drivers.",
            "Several firms are pairing the trackers with solar-backed connectivity at depots so data keeps flowing during power cuts in Lae.",
            "Industry representatives said better visibility should reduce cargo losses and give customers more accurate delivery times.",
        ),
    },
    {
        "title": "Full Replay: Morobe Cultural & Youth Sports Tournament Draws Record Crowds in Lae",
        "category": "sports-culture",
        "province": "MOROBE",
        "kicker": "Sports & Culture",
        "summary": "Watch highlights and interviews from our multi-camera field broadcast team at Sir Ignatius Kilage Stadium.",
        "hours_ago": 5,
        "body": p(
            "Thousands of spectators filled Sir Ignatius Kilage Stadium over the weekend for the Morobe Cultural &amp; Youth Sports Tournament, with teams and cultural groups travelling in from across the province.",
            "The PNG Digicast Media field team broadcast the finals live on Facebook and YouTube using a four-camera setup and a bonded-cellular uplink, allowing families in the districts and overseas to watch along.",
            "Organisers thanked volunteers, sponsors and the Lae City Authority for supporting the event, and said planning has already started for next year.",
            "The full replay and highlight interviews are available on the PNG Digicast Media Facebook page and YouTube channel.",
        ),
    },
    {
        "title": "Why Hybrid Solar + Starlink Systems Are Replacing VSAT in Rural PNG",
        "category": "tech-ict-blog",
        "kicker": "Tech & ICT Blog",
        "summary": "Lower latency, smaller power draw and simpler installation are changing how remote sites in PNG get online. Here's what to consider before you switch.",
        "hours_ago": 9,
        "body": p(
            "For years, VSAT was the only option for remote PNG sites that needed internet. It worked, but it was expensive, slow to respond and power-hungry. Low-earth-orbit satellite services have changed that equation.",
        )
        + "<h2>What changes when you switch</h2>"
        + "<ul><li><strong>Latency:</strong> video calls and cloud apps feel responsive instead of delayed.</li><li><strong>Power:</strong> a modern terminal and router can run on a modest solar and lithium system.</li><li><strong>Installation:</strong> a kit can be mounted and online in an afternoon.</li></ul>"
        + "<h2>Sizing the solar side</h2>"
        + p(
            "The most common mistake is undersizing batteries. Work out the terminal and router draw, add any laptops or lights you want on backup, and plan for at least two cloudy days of autonomy.",
            "Lithium iron phosphate (LiFePO4) batteries cost more up front but last far longer than lead-acid in PNG's heat, which usually makes them cheaper over the life of the system.",
        )
        + "<h2>Plan for the site, not just the kit</h2>"
        + p(
            "Mounting, cable runs, lightning protection and who will look after the system locally matter as much as the equipment. A site survey before you buy saves money later.",
        ),
    },
    {
        "title": "Unitech Students Showcase Renewable Microgrid Prototypes in Lae",
        "category": "education",
        "province": "MOROBE",
        "kicker": "Education",
        "summary": "Engineering students presented small-scale solar microgrid designs aimed at powering village schools and health centres.",
        "hours_ago": 26,
        "body": p(
            "Engineering students at the PNG University of Technology in Lae presented working prototypes of renewable microgrids designed for village schools and rural health centres.",
            "The projects combined solar panels, battery storage and smart controllers that prioritise essential loads such as vaccine fridges and lighting when power runs low.",
            "Lecturers said the designs reflect real problems students see in their home provinces, and encouraged industry partners to support field trials.",
        ),
    },
    {
        "title": "How Local SMEs in Lae Can Cut Internet Downtime by 90%",
        "category": "tech-ict-blog",
        "kicker": "Sponsored Feature",
        "summary": "Backup links, solar-backed routers and a few simple network habits can keep a small business online through outages.",
        "is_sponsored": True,
        "sponsor_name": "Digicast ICT",
        "hours_ago": 30,
        "body": p(
            "For many Lae businesses, losing internet means losing sales: EFTPOS stops, orders go unanswered and staff sit idle. Most downtime comes from three causes — power cuts, a single internet link, and equipment that has never been maintained.",
        )
        + "<h2>Three practical fixes</h2>"
        + "<ol><li><strong>Put the network on backup power.</strong> A small lithium UPS or solar kit keeps the router and terminal running through PNG Power outages.</li><li><strong>Add a second link.</strong> Pair a satellite service with a mobile data router so traffic fails over automatically.</li><li><strong>Schedule a health check.</strong> Firmware updates, tidy cabling and a weatherproofed rooftop install prevent many faults.</li></ol>"
        + p(
            "Digicast ICT designs and installs these systems for SMEs across Lae and Morobe. Request a free site quote on our Services page.",
        ),
    },
    {
        "title": "Lae City Authority Announces Night-Market Safety Upgrades at Eriku",
        "category": "lae-morobe",
        "province": "MOROBE",
        "kicker": "Lae City",
        "summary": "New lighting and camera coverage aims to make evening trading safer for vendors and shoppers.",
        "hours_ago": 34,
        "body": p(
            "The Lae City Authority says new street lighting and solar-powered camera coverage will be installed around the Eriku night-market area to improve safety for vendors and shoppers.",
            "Vendors welcomed the plan, saying better lighting would encourage more families to shop in the evening.",
            "The authority said work would be staged to avoid disrupting trading hours.",
        ),
    },
    {
        "title": "Bulolo Coffee Growers Use WhatsApp Groups to Track Prices and Buyers",
        "category": "business",
        "province": "MOROBE",
        "kicker": "Agriculture",
        "summary": "Smallholders say sharing daily prices on their phones has helped them negotiate better deals at the roadside and in Lae.",
        "hours_ago": 50,
        "body": p(
            "Coffee growers around Bulolo say simple WhatsApp groups have changed how they sell, with members sharing daily buyer prices from Lae and the Highlands.",
            "Group organisers say the biggest challenge is keeping phones charged in villages without power, and some have pooled money for small solar chargers.",
            "Buyers say the groups have also made it easier to organise collection runs.",
        ),
    },
    {
        "title": "Huon Gulf Secondary Schools Begin Online Exam Registration Trial",
        "category": "education",
        "province": "MOROBE",
        "kicker": "Education",
        "summary": "A pilot lets school administrators register Grade 10 and 12 candidates online instead of travelling to Lae.",
        "hours_ago": 72,
        "body": p(
            "Several secondary schools in Huon Gulf District have started registering examination candidates online as part of a pilot, saving administrators the trip to Lae.",
            "Principals said a stable connection at the school was the key to making the system work, and asked for training for more staff before the next intake.",
        ),
    },
    {
        "title": "Church Youth Rally in Lae to Be Streamed Live Across Morobe",
        "category": "sports-culture",
        "province": "MOROBE",
        "kicker": "Sports & Culture",
        "summary": "Organisers say the livestream will let families in remote districts join the weekend programme.",
        "hours_ago": 80,
        "body": p(
            "A weekend youth rally organised by Lae churches will be streamed live on Facebook and YouTube, organisers have confirmed.",
            "PNG Digicast Media will provide multi-camera coverage and on-screen updates throughout the programme.",
        ),
    },
    {
        "title": "Choosing the Right Lithium Battery for a Rural Clinic Solar System",
        "category": "solar-power",
        "kicker": "Solar Power",
        "summary": "Capacity, cycle life and heat tolerance matter more than headline price. A plain-language checklist for health facility managers.",
        "hours_ago": 110,
        "body": p(
            "Clinic managers are often offered batteries on price alone. In PNG's heat, the cheapest option is rarely the cheapest over five years.",
        )
        + "<h2>Checklist</h2>"
        + "<ul><li>Usable capacity (kWh) at your expected depth of discharge</li><li>Rated cycle life and warranty terms</li><li>Operating temperature range</li><li>Built-in battery management and monitoring</li><li>Local support for replacement and servicing</li></ul>"
        + p("Get these right and the vaccine fridge, lights and radio stay on when the grid or generator doesn't."),
    },
    {
        "title": "National Government Outlines Rural Broadband Priorities for 2027",
        "category": "png-national",
        "kicker": "PNG National",
        "summary": "Officials say schools, health centres and district offices will be first in line as new connectivity funding is rolled out province by province.",
        "province": "NCD",
        "hours_ago": 7,
        "body": p(
            "The National Government has outlined its priorities for expanding broadband to rural communities in 2027, saying schools, health centres and district administration offices will be connected first.",
            "Officials in Port Moresby said provinces would be asked to nominate sites, with a mix of satellite, fibre and wireless links depending on terrain.",
            "Provincial administrations, including Morobe, have already begun their own deployments, and officials said national and provincial programs would be coordinated to avoid duplication.",
        ),
    },
    {
        "title": "Madang Lodges Turn to Starlink as Tourism Bookings Recover",
        "category": "starlink-ict",
        "kicker": "Starlink & ICT",
        "summary": "Operators along the north coast say reliable guest Wi-Fi is now expected by visitors and has become essential for online bookings.",
        "province": "MADANG",
        "hours_ago": 12,
        "body": p(
            "Lodge and guesthouse operators around Madang say satellite internet has changed how they run their businesses, from taking bookings online to processing card payments on site.",
            "Owners told PNG Digicast Media that guests now ask about Wi-Fi before they ask about meals, and that a dependable connection has helped them compete with larger hotels.",
            "Several operators have paired their connections with solar backup so the network stays up when the grid fails.",
        ),
    },
    {
        "title": "Mt Hagen Market Vendors Adopt Mobile Money for Fresh Produce Sales",
        "category": "business",
        "kicker": "Highlands Business",
        "summary": "Vendors at the main market say digital payments are reducing the risk of carrying cash and helping them keep simple sales records.",
        "province": "WESTERN_HIGHLANDS",
        "hours_ago": 20,
        "body": p(
            "Fresh produce vendors at the Mt Hagen market are increasingly accepting mobile money, saying it reduces the risk of carrying large amounts of cash home.",
            "Some vendors said seeing their sales on their phones has helped them understand which days and products earn the most.",
            "Market organisers said more awareness and better network coverage would encourage others to take it up.",
        ),
    },
    {
        "title": "Kokopo Hosts Inter-Provincial Youth Rugby League Carnival",
        "category": "sports-culture",
        "kicker": "Sports & Culture",
        "summary": "Teams from across the New Guinea Islands competed over three days, with organisers praising strong crowds and community support.",
        "province": "EAST_NEW_BRITAIN",
        "hours_ago": 40,
        "body": p(
            "Young players from across the New Guinea Islands competed in a three-day rugby league carnival in Kokopo, with large crowds turning out for the finals.",
            "Organisers thanked volunteers, sponsors and local leaders, and said the carnival gives young players a pathway into representative football.",
        ),
    },
    {
        "title": "Solar Kits Keep Vaccine Fridges Running at Enga Health Centres",
        "category": "solar-power",
        "kicker": "Solar Power",
        "summary": "Health workers say reliable solar power has reduced vaccine losses and allowed clinics to stay open after dark.",
        "province": "ENGA",
        "hours_ago": 60,
        "body": p(
            "Health centres in Enga Province are using solar power systems to keep vaccine fridges running, after years of unreliable generator fuel supplies.",
            "Health workers said the systems also power lights for night deliveries and radios for calling ahead to referral hospitals.",
            "Provincial health officials said maintenance training for local staff is key to keeping the systems working long-term.",
        ),
    },
    {
        "title": "Alotau Schools Begin Digital Library Pilot in Milne Bay",
        "category": "education",
        "kicker": "Education",
        "summary": "Offline digital libraries loaded with textbooks and reading material are being trialled in several schools.",
        "province": "MILNE_BAY",
        "hours_ago": 90,
        "body": p(
            "Several schools in and around Alotau have begun trialling offline digital libraries, giving students access to textbooks and reading material on tablets without needing an internet connection.",
            "Teachers said the content is updated when a connection is available, so students in remote areas are not left behind.",
        ),
    },
    {
        "title": "Bougainville Cocoa Cooperatives Track Exports With Shared Data Platform",
        "category": "business",
        "kicker": "Islands Business",
        "summary": "Cooperatives say shared records are helping them meet buyer quality requirements and negotiate better prices.",
        "province": "BOUGAINVILLE",
        "hours_ago": 100,
        "body": p(
            "Cocoa cooperatives in the Autonomous Region of Bougainville are using a shared data platform to record harvests, fermentation and quality checks.",
            "Cooperative leaders said buyers increasingly want proof of quality and origin, and better records have strengthened their position in price negotiations.",
        ),
    },
    {
        "title": "Goroka Students Build Low-Cost Weather Stations for Coffee Farmers",
        "category": "starlink-ict",
        "kicker": "Starlink & ICT",
        "summary": "Students say rainfall and temperature data could help farmers time picking and drying.",
        "province": "EASTERN_HIGHLANDS",
        "hours_ago": 130,
        "body": p(
            "Students in Goroka have built low-cost weather stations that send rainfall and temperature readings to a simple online dashboard.",
            "They say the data could help coffee farmers in the Eastern Highlands plan picking and drying around the weather.",
        ),
    },
]

LIVE_UPDATES = [
    (0, "8:05 AM • Broadcast Ready", "Broadcast feed tested and ready", "Feed tested and ready for this morning's provincial briefing in Lae."),
    (12, "8:17 AM • Field Uplink", "Bonded-cellular uplink deployed", "Mobile bonded-cellular uplink deployed for smooth HD streaming over Digicel & Vodafone networks."),
    (30, "8:35 AM • Live Desk", "Briefing underway", "The Provincial Administrator has opened the briefing with an update on rural connectivity sites in Markham and Huon Gulf."),
    (44, "8:49 AM • Community Desk", "Send us your announcements", "Submit your community announcement, press release, or event schedule to pngdigicastmedia@gmail.com."),
]


class Command(BaseCommand):
    help = "Seed PNG Digicast Media with sample categories, articles, a live broadcast and ad slots."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing articles, categories, broadcasts and ads before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            LiveUpdate.objects.all().delete()
            LiveBroadcast.objects.all().delete()
            Article.objects.all().delete()
            Category.objects.all().delete()
            AdBanner.objects.all().delete()
            self.stdout.write(self.style.WARNING("Existing newsroom content deleted."))

        now = timezone.now()

        for old_slug, new_slug in CATEGORY_RENAMES.items():
            if not Category.objects.filter(slug=new_slug).exists():
                Category.objects.filter(slug=old_slug).update(slug=new_slug)

        categories = {}
        for name, slug, order, description, show_in_nav in CATEGORIES:
            category, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "display_order": order,
                    "description": description,
                    "show_in_nav": show_in_nav,
                },
            )
            categories[slug] = category
        self.stdout.write(f"Categories: {len(categories)}")

        created_articles = 0
        for data in ARTICLES:
            data = dict(data)
            hours_ago = data.pop("hours_ago")
            category = categories[data.pop("category")]
            article, created = Article.objects.get_or_create(
                title=data["title"],
                defaults={
                    **data,
                    "category": category,
                    "published_at": now - timedelta(hours=hours_ago),
                    "is_published": True,
                },
            )
            created_articles += int(created)
            if not created:
                # Bring stories from older seeds up to date (province / new category).
                changed = False
                if data.get("province") and not article.province:
                    article.province = data["province"]
                    changed = True
                if article.category_id != category.pk:
                    article.category = category
                    changed = True
                if changed:
                    article.save()
        self.stdout.write(f"Articles created: {created_articles} (total {Article.objects.count()})")

        broadcast, created = LiveBroadcast.objects.get_or_create(
            title="Morobe Provincial Briefing — Rural Connectivity Update",
            defaults={
                "youtube_or_facebook_embed_url": "",
                "is_live_now": True,
                "sponsor_name": "Your Event Sponsor Name",
                "sponsor_link": "",
                "scheduled_time": now.replace(minute=0, second=0, microsecond=0),
                "description": (
                    "Live from Lae: the Provincial Administration's briefing on satellite internet and solar "
                    "deployments for schools, aid posts and district stations. Paste the YouTube or Facebook "
                    "live link in the admin to show the player."
                ),
            },
        )
        if created:
            base_time = now - timedelta(minutes=50)
            for offset, label, headline, content in LIVE_UPDATES:
                LiveUpdate.objects.create(
                    broadcast=broadcast,
                    timestamp_label=label,
                    headline=headline,
                    content=content,
                    created_at=base_time + timedelta(minutes=offset),
                )
        LiveBroadcast.objects.get_or_create(
            title="Lae Church Youth Rally — Live Multi-Camera Coverage",
            defaults={
                "is_live_now": False,
                "scheduled_time": now + timedelta(days=5),
                "description": "Saturday programme streamed live on Facebook and YouTube.",
            },
        )
        self.stdout.write(f"Live broadcasts: {LiveBroadcast.objects.count()} (updates {LiveUpdate.objects.count()})")

        ad_defaults = [
            (
                "House Ad — Leaderboard",
                AdBanner.Placement.LEADERBOARD,
                "YOUR LAE BUSINESS BANNER HERE (728 × 90)",
                "Reach thousands of Morobe readers & livestream viewers. Contact: +675 7352 7907 • pngdigicastmedia@gmail.com",
            ),
            (
                "Digicast ICT — Sidebar",
                AdBanner.Placement.SIDEBAR,
                "Starlink + Solar for Your Site",
                "Stay online through PNG Power outages. Free site quotes across Morobe — call +675 7352 7907.",
            ),
            (
                "House Ad — In-Article",
                AdBanner.Placement.IN_ARTICLE,
                "Advertise here — reach engaged Morobe readers",
                "In-article banners, sponsored stories and livestream sponsorships. WhatsApp +675 7352 7907.",
            ),
        ]
        for client, placement, headline, subtext in ad_defaults:
            AdBanner.objects.get_or_create(
                client_name=client,
                placement=placement,
                defaults={
                    "fallback_headline": headline,
                    "fallback_subtext": subtext,
                    "target_url": "",
                    "start_date": timezone.localdate() - timedelta(days=1),
                    "is_active": True,
                },
            )
        self.stdout.write(f"Ad banners: {AdBanner.objects.count()}")

        self.stdout.write(self.style.SUCCESS("PNG Digicast Media sample content is ready."))
