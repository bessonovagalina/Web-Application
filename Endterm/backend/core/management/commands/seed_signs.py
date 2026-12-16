from django.core.management.base import BaseCommand
from core.models import ZodiacSign

SIGNS = [
 ("Aries","♈","Fire","Mar 21 – Apr 19","A prompt for courage: what would you begin if you gave yourself permission?"),
 ("Taurus","♉","Earth","Apr 20 – May 20","A prompt for grounding: notice the small comforts that help you feel steady."),
 ("Gemini","♊","Air","May 21 – Jun 20","A prompt for curiosity: which conversation or new idea stayed with you today?"),
 ("Cancer","♋","Water","Jun 21 – Jul 22","A prompt for care: what would make your surroundings feel more welcoming?"),
 ("Leo","♌","Fire","Jul 23 – Aug 22","A prompt for expression: name something you are proud of, however small."),
 ("Virgo","♍","Earth","Aug 23 – Sep 22","A prompt for clarity: which manageable task would make tomorrow easier?"),
 ("Libra","♎","Air","Sep 23 – Oct 22","A prompt for balance: where could you create more space for your own needs?"),
 ("Scorpio","♏","Water","Oct 23 – Nov 21","A prompt for depth: which feeling deserves a little more attention?"),
 ("Sagittarius","♐","Fire","Nov 22 – Dec 21","A prompt for discovery: what experience would expand your perspective?"),
 ("Capricorn","♑","Earth","Dec 22 – Jan 19","A prompt for progress: celebrate one realistic step toward a goal."),
 ("Aquarius","♒","Air","Jan 20 – Feb 18","A prompt for imagination: what could you approach in a different way?"),
 ("Pisces","♓","Water","Feb 19 – Mar 20","A prompt for reflection: what moment brought a sense of wonder today?"),
]

class Command(BaseCommand):
    help = "Create or update the public zodiac reference data"
    def handle(self, *args, **kwargs):
        for i,(name,symbol,element,dates,description) in enumerate(SIGNS, start=1):
            ZodiacSign.objects.update_or_create(slug=name.lower(), defaults={
                "name":name,"symbol":symbol,"element":element,"dates":dates,
                "description":description,"position":i})
        self.stdout.write(self.style.SUCCESS("12 zodiac signs ready"))
