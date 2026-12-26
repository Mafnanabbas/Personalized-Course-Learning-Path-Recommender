from django.core.management.base import BaseCommand
from pages.models import Pathway, CourseTopic

TOPIC_BANK = {
    "Programming Fundamentals": ["Variables & Data Types", "Loops & Conditionals", "Functions & Recursion", "File Handling"],
    "OOP": ["Classes & Objects", "Encapsulation & Inheritance", "Polymorphism", "Design Patterns"],
    "Data Structures": ["Arrays & Linked Lists", "Stacks & Queues", "Trees & Graphs", "Sorting & Searching"],
    "Machine Learning": ["Data Preprocessing", "Linear & Logistic Regression", "KNN & Cosine Similarity", "Model Evaluation"],
    "Mathematics": ["Algebra & Functions", "Calculus & Derivatives", "Matrices & Linear Algebra", "Probability & Statistics"],
    "Physics": ["Mechanics & Motion", "Electricity & Magnetism", "Waves & Optics", "Modern Physics"],
    "Computer Science": ["Logic Gates & Binary", "Networking Basics", "Operating Systems", "SQL & Databases"],
    "Database Systems": ["ER Modeling", "Normalization", "SQL Joins & Subqueries", "Indexing & Transactions"],
}

class Command(BaseCommand):
    help = "Seeds topic-wise syllabus items for all pathways."

    def handle(self, *args, **kwargs):
        count = 0
        for pathway in Pathway.objects.all():
            subjects = pathway.subjects_to_opt or []
            for subj in subjects:
                topics = TOPIC_BANK.get(subj, [f"Introduction to {subj}", f"Core Concepts of {subj}", f"Applied {subj}", f"{subj} Practice & Review"])
                for idx, title in enumerate(topics, start=1):
                    _, created = CourseTopic.objects.get_or_create(
                        pathway=pathway,
                        subject_name=subj,
                        topic_title=title,
                        defaults={'order': idx},
                    )
                    if created:
                        count += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {count} new course topics across all pathways."))