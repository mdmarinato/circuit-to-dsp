"""Verify pinned external RC decks through Studio and numerical oracles."""
import argparse
import json
import math
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

import numpy as np

from app import ConverterHandler
from scripts.report_rc_fidelity import FS, SAMPLES, errors, render_filter
from scripts.spice_decks import ac_responses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Original pinned neospice or SpiceSharp deck")
    parser.add_argument("--profile", choices=("neospice", "spicesharp"), default="neospice")
    args = parser.parse_args()
    raw = args.original.read_bytes()
    digest = sha256(raw).hexdigest()
    if args.profile == "spicesharp":
        pinned = "9357299ada9c0b779d96c6410efb15e7816c5b122783012c70b62fb5e7b0cca1"
        frequency = [.1, 1., 10., 15.915, 30., 100., 300., 1000.]
        labels, lines = ["10k", "1u"], [3, 7]
        resistance, capacitance = 10000, .000001
    else:
        pinned = "9082a19d2b95ef812b199d22788f431f0a471ba6f6b436e3ce4c52f6b5537e9a"
        frequency = [100., 1000., 6000., 12000., 18000., 22000., 23268., 23900.]
        labels, lines = ["1k", "1n"], [2, 5]
        resistance, capacitance = 1000, .000000001
    if digest != pinned:
        raise ValueError("Use the exact deck from the pinned upstream source.")
    freq = np.array(frequency)
    mapped = FS / np.pi * np.tan(np.pi * freq / FS)
    # Frozen independently specified values; never fit an oracle to the conversion.
    reference = 1 / (1 + 2j * np.pi * mapped * resistance * capacitance)

    def post(server, path, body):
        with closing(HTTPConnection(*server.server_address, timeout=10)) as client:
            client.request('POST', path, body, {'Content-Type': 'text/plain'})
            response = client.getresponse()
            return response.status, response.read()

    exports = []
    with patch('app.subprocess.run', side_effect=AssertionError('no source execution')), \
            HTTPServer(('127.0.0.1', 0), ConverterHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mount in ('', '/circuit2vult'):
                assert post(server, mount + '/convert', raw)[0] == 422
                status, body = post(server, mount + '/circuit-graph', raw)
                assert status == 200, body
                data = json.loads(body)
                audit = data['graph']['native_spice']
                assert audit['source_sha256'] == digest
                assert [audit['test_source']['line'], audit['ac_sweep']['line']] == lines
                assert [p['origin']['value_label'] for p in data['graph']['components']] == labels
                status, code = post(server, mount + '/convert', data['netlist'].encode())
                assert status == 200, code
                exports.append(code)
        finally:
            server.shutdown()
            thread.join()
    assert len(exports) == 2 and exports[0] == exports[1]
    # The SpiceSharp case needs more than the default impulse window.
    stimulus = np.zeros(max(SAMPLES, math.ceil(34 * resistance * capacitance * FS)))
    stimulus[0] = 1
    y, kernel = render_filter(exports[0].decode(), stimulus)
    if abs(y[-1]) > 1e-12:
        raise ValueError("Vult impulse still has a measurable tail.")
    f_response = np.exp(-2j * np.pi * freq[:, None] * np.arange(len(y)) / FS) @ y
    if not np.isfinite(f_response).all():
        raise ValueError("Non-finite compiled response.")
    delta = errors(f_response, reference)
    # Use independent fixed R/C data for the simulator; no original uploaded card is executed.
    oracle_deck = f".netlist\nRref in out {resistance}\nCref out 0 {capacitance:.12f}\n.end"
    simulated = np.asarray(ac_responses({'reference': oracle_deck}, mapped)['reference'])
    if not np.isfinite(simulated).all():
        raise ValueError("Non-finite ngspice reference.")
    spice_delta = errors(f_response, simulated)
    assert spice_delta['max_gain_db'] < .001 and spice_delta['max_phase_deg'] < .01, spice_delta
    assert delta['max_gain_db'] < .001 and delta['max_phase_deg'] < .01, delta
    # A +20% R control, with C unchanged, must cross the same thresholds.
    wrong = errors(f_response, 1 / (1 + 2j * np.pi * mapped * (1.2 * resistance) * capacitance))
    assert wrong['max_gain_db'] > .1 and wrong['max_phase_deg'] > 1, wrong
    print(json.dumps({
        'profile': args.profile, 'input_sha256': digest, 'vult_sha256': sha256(exports[0]).hexdigest(),
        'compiled_kernel_sha256': kernel, 'routes': ['/', '/circuit2vult/'],
        'sample_rate_hz': FS, 'impulse_samples': len(y), 'digital_frequencies_hz': freq.tolist(),
        'mapped_frequencies_hz': mapped.tolist(), 'errors': delta,
        'ngspice_errors': spice_delta, 'mutant_20_percent_wrong_r': wrong,
    }, indent=2))


if __name__ == '__main__':
    main()
