"""Build a reproducible Philadelphia restaurant subset from Yelp JSONL or joined CSVs."""

import argparse
import csv
import hashlib
import json
import random
import shutil
import subprocess
import tempfile
import zipfile
from collections import Counter, defaultdict
from io import TextIOWrapper
from pathlib import Path


FILES = ('yelp_academic_dataset_business.json', 'yelp_academic_dataset_review.json')
FIELDS = ('business_id', 'business_name', 'city', 'categories', 'review_id',
          'clean_text', 'review_stars', 'date')
SOURCE = 'https://www.kaggle.com/datasets/yelp-dataset/yelp-dataset/data'
ARCHIVE_SOURCE = 'https://www.kaggle.com/datasets/reisdrj/finaldata'
ARCHIVE_FILES = ('data_philadelphia.csv', 'Philadelphia_data.csv')


def download(directory):
    directory.mkdir(parents=True, exist_ok=True)
    cli = shutil.which('kaggle')
    if not cli:
        raise SystemExit('Kaggle CLI is unavailable. Install kaggle or supply both JSON files in the input directory.')
    for filename in FILES:
        target = directory / filename
        if target.is_file() and target.stat().st_size:
            continue
        with tempfile.TemporaryDirectory(dir=directory) as scratch:
            subprocess.run([cli, 'datasets', 'download', 'yelp-dataset/yelp-dataset/4',
                            '--file', filename, '--path', scratch], check=True)
            downloaded = Path(scratch) / filename
            if not downloaded.exists():
                archives = list(Path(scratch).glob('*.zip'))
                if len(archives) != 1:
                    raise ValueError(f'Expected {filename} or its ZIP archive')
                with zipfile.ZipFile(archives[0]) as archive:
                    with archive.open(filename) as source, downloaded.open('wb') as dest:
                        shutil.copyfileobj(source, dest)
            downloaded.replace(target)


def records(path):
    with path.open(encoding='utf-8-sig') as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def csv_records(archive, member):
    with archive.open(member) as raw, TextIOWrapper(raw, encoding='utf-8-sig', newline='') as source:
        yield from csv.DictReader(source)


def priority(seed, identifier):
    return hashlib.sha256(f'{seed}:{identifier}'.encode()).digest()


def build(directory, output, business_count, review_count, seed):
    build_subset(records(directory / FILES[0]), records(directory / FILES[1]),
                 output, business_count, review_count, seed, SOURCE)


def build_from_archive(path, output, business_count, review_count, seed):
    with path.open('rb') as source:
        archive_sha256 = hashlib.file_digest(source, 'sha256').hexdigest()
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            missing = set(ARCHIVE_FILES).difference(archive.namelist())
            if missing:
                raise ValueError('Missing archive files: ' + ', '.join(sorted(missing)))
            build_subset(csv_records(archive, ARCHIVE_FILES[0]), csv_records(archive, ARCHIVE_FILES[1]),
                         output, business_count, review_count, seed, ARCHIVE_SOURCE,
                         archive_sha256=archive_sha256, archive_members=list(ARCHIVE_FILES))


def build_subset(business_rows, review_rows, output, business_count, review_count, seed,
                 source_url, **source_details):
    if not 1 <= business_count <= review_count:
        raise ValueError('Expected 1 <= business count <= review count')
    businesses = {}
    for row in business_rows:
        categories = {part.strip().casefold() for part in (row.get('categories') or '').split(',')}
        if (row['city'].strip().casefold() == 'philadelphia' and row['state'] == 'PA'
                and 'restaurants' in categories and row['name'].strip()):
            businesses[row['business_id']] = row

    # Restrict the sampling frame to restaurants with enough reviews for a useful cap.
    minimum = (review_count + business_count - 1) // business_count
    eligible = [identifier for identifier, row in businesses.items()
                if int(float(row.get('review_count') or 0)) >= minimum]
    selected = sorted(eligible, key=lambda identifier: priority(seed, identifier))[:business_count]
    if len(selected) != business_count:
        raise ValueError(f'Only {len(selected)} restaurants meet the review-count threshold')
    quotas = dict.fromkeys(selected, review_count // business_count)
    for identifier in selected[:review_count % business_count]:
        quotas[identifier] += 1

    rng = random.Random(seed)
    samples, counts, seen_ids = defaultdict(list), Counter(), set()
    for row in review_rows:
        identifier = row['business_id']
        if identifier not in quotas or not row['review_id'].strip() or row['review_id'] in seen_ids:
            continue
        text = row.get('text') or ''
        if not text.strip():
            continue
        seen_ids.add(row['review_id'])
        counts[identifier] += 1
        sample = samples[identifier]
        if len(sample) < quotas[identifier]:
            sample.append(row)
        else:
            position = rng.randrange(counts[identifier])
            if position < quotas[identifier]:
                sample[position] = row

    shortages = [identifier for identifier in selected if len(samples[identifier]) < quotas[identifier]]
    if shortages:
        raise ValueError(f'{len(shortages)} restaurants fell below quota after cleaning. Verify the input release or change the seed.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=output.parent,
                                     delete=False) as target:
        temporary = Path(target.name)
        try:
            writer = csv.DictWriter(target, fieldnames=FIELDS)
            writer.writeheader()
            for identifier in selected:
                business = businesses[identifier]
                for row in sorted(samples[identifier], key=lambda review: review['review_id']):
                    writer.writerow(dict(business_id=identifier, business_name=business['name'],
                                         city=business['city'], categories=business['categories'],
                                         review_id=row['review_id'], clean_text=row['text'].strip(),
                                         review_stars=row['stars'], date=row['date']))
        except BaseException:
            target.close()
            temporary.unlink(missing_ok=True)
            raise
    temporary.replace(output)
    categories = Counter(category.strip() for identifier in selected
                         for category in businesses[identifier]['categories'].split(','))
    with output.open('rb') as data:
        checksum = hashlib.file_digest(data, 'sha256').hexdigest()
    manifest = dict(source=source_url, seed=seed, city='Philadelphia', state='PA',
                    category='Restaurants', minimum_metadata_review_count=minimum,
                    eligible_businesses=len(eligible), businesses=business_count, reviews=review_count,
                    sample_method='SHA-256 ordering of businesses, then seeded per-business reservoir sampling',
                    category_counts=dict(categories.most_common()), sha256=checksum, **source_details)
    output.with_suffix('.manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'{output}: {review_count} reviews across {business_count} businesses')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=Path('data/raw'))
    parser.add_argument('--output', type=Path, default=Path('data/philadelphia_yelp.csv'))
    parser.add_argument('--businesses', type=int, default=466)
    parser.add_argument('--reviews', type=int, default=9130)
    parser.add_argument('--seed', type=int, default=547)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--download', action='store_true')
    source.add_argument('--archive', type=Path, help='ZIP containing the two Philadelphia CSVs')
    args = parser.parse_args()
    if args.archive:
        build_from_archive(args.archive, args.output, args.businesses, args.reviews, args.seed)
    else:
        if args.download:
            download(args.input_dir)
        build(args.input_dir, args.output, args.businesses, args.reviews, args.seed)
