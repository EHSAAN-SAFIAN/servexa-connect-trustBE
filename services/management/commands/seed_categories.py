from django.core.management.base import BaseCommand
from services.models import Category

class Command(BaseCommand):
    help = 'Seed the database with initial categories'

    def handle(self, *args, **kwargs):
        categories = [
            'Electrician',
            'Plumbing',
            'AC Repair',
            'Handyman',
            'Painting',
            'Cleaning',
            'Gardening',
            'Security'
        ]
        
        for name in categories:
            category, created = Category.objects.get_or_create(name=name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Successfully created category: {name}'))
            else:
                self.stdout.write(self.style.WARNING(f'Category already exists: {name}'))
