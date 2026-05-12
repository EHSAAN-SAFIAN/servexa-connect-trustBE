from django.core.management.base import BaseCommand
from services.models import Category
from workers.models import Worker
import random

class Command(BaseCommand):
    help = 'Seed the database with initial workers'

    def handle(self, *args, **kwargs):
        categories = Category.objects.all()
        if not categories.exists():
            self.stdout.write(self.style.ERROR('No categories found. Please run seed_categories first.'))
            return

        worker_data = [
            {'name': 'Alex Rivera', 'role': 'Electrician', 'rate': 45, 'rating': 4.9, 'trust': 98, 'jobs': 234},
            {'name': 'Priya Sharma', 'role': 'Plumbing', 'rate': 40, 'rating': 4.8, 'trust': 96, 'jobs': 189},
            {'name': 'Marcus Chen', 'role': 'AC Repair', 'rate': 50, 'rating': 4.9, 'trust': 99, 'jobs': 312},
            {'name': 'Sarah Kim', 'role': 'Handyman', 'rate': 35, 'rating': 4.7, 'trust': 94, 'jobs': 156},
            {'name': 'Omar Hassan', 'role': 'Painting', 'rate': 38, 'rating': 4.8, 'trust': 97, 'jobs': 201},
            {'name': 'Lisa Wang', 'role': 'Electrician', 'rate': 42, 'rating': 4.6, 'trust': 92, 'jobs': 145},
        ]

        for data in worker_data:
            try:
                category = Category.objects.get(name=data['role'])
                worker, created = Worker.objects.get_or_create(
                    name=data['name'],
                    category=category,
                    defaults={
                        'hourly_rate': data['rate'],
                        'rating': data['rating'],
                        'trust_score': data['trust'],
                        'jobs_completed': data['jobs'],
                        'is_verified': True,
                        'bio': f"Hi, I'm {data['name']}, a professional {data['role']} with years of experience."
                    }
                )
                if created:
                    self.stdout.write(self.style.SUCCESS(f'Successfully created worker: {data["name"]}'))
                else:
                    self.stdout.write(self.style.WARNING(f'Worker already exists: {data["name"]}'))
            except Category.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Category {data["role"]} does not exist for worker {data["name"]}'))
