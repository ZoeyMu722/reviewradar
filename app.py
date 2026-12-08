"""Run the ReviewRadar browser demo on localhost."""
import argparse
import json
import logging
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4

from explanations import ComparisonGenerator
from reviewradar import ASPECTS, SearchEngine, search, search_options

PAGE = Path(__file__).with_name('index.html')


def serve(engine, port, generator=None):
    comparisons = OrderedDict()

    class Handler(BaseHTTPRequestHandler):
        def send_body(self, status, body, content_type):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, status, payload):
            self.send_body(status, json.dumps(payload).encode(), 'application/json; charset=utf-8')

        def do_GET(self):
            path = self.path.split('?', 1)[0]
            if path in ('/', '/index.html'):
                self.send_body(200, PAGE.read_bytes(), 'text/html; charset=utf-8')
            elif path == '/api/cuisines':
                self.send_json(200, engine.cuisines)
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path not in ('/api/search', '/api/explain'):
                self.send_error(404)
                return
            try:
                size = int(self.headers.get('Content-Length', 0))
                if not 1 <= size <= 16384:
                    raise ValueError('Invalid request size.')
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError('Invalid request body.')
                if self.path == '/api/explain':
                    if generator is None:
                        raise ValueError('Start the server with --rag-model to generate explanations.')
                    token = data.get('token')
                    if not isinstance(token, str) or token not in comparisons:
                        raise ValueError('Run the search again before generating an explanation.')
                    self.send_json(200, generator.compare(comparisons[token]))
                    return
                query = data.get('query')
                cuisine = data.get('cuisine', 'Auto')
                if not isinstance(query, str) or len(query) > 500:
                    raise ValueError('Enter a query of up to 500 characters.')
                if cuisine not in ('Auto', 'Any cuisine', *engine.cuisines):
                    raise ValueError('Choose a cuisine from the list.')
                values = data.get('weights', {})
                if not isinstance(values, dict):
                    raise ValueError('Invalid weights.')
                weights = {aspect: float(values.get(aspect, 1)) for aspect in ASPECTS}
                result = search(engine, query, cuisine, weights)
                if generator is not None and len(result['weighted']) >= 2:
                    token = uuid4().hex
                    comparisons[token] = result['weighted'][:2]
                    if len(comparisons) > 30:
                        comparisons.popitem(last=False)
                    result['comparison_token'] = token
                self.send_json(200, result)
            except (ValueError, TypeError, OverflowError) as error:
                self.send_json(400, {'error': str(error)})
            except OSError:
                logging.exception('Model loading failed')
                self.send_json(503, {'error': 'The explanation model could not be loaded. Download it or drop --local-only.'})
            except Exception:
                logging.exception('Search failed')
                self.send_json(500, {'error': 'Search failed. Check the server log.'})

    with HTTPServer(('127.0.0.1', port), Handler) as server:
        print(f'ReviewRadar: http://127.0.0.1:{server.server_port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    search_options(parser)
    parser.add_argument('--port', type=int, default=7860)
    parser.add_argument('--rag-model', help='Local or Hugging Face instruction model, such as Qwen/Qwen2.5-0.5B-Instruct')
    args = parser.parse_args()
    generator = ComparisonGenerator(args.rag_model, args.local_only) if args.rag_model else None
    serve(SearchEngine(args.data, args.model, args.backend, args.local_only), args.port, generator)

