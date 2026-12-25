"""Verify one untouched neospice RC deck through Studio and numerical oracles."""
import argparse
import json
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

import numpy as np

from app import ConverterHandler
from scripts.report_rc_fidelity import FS, errors, impulse
from scripts.spice_decks import ac_responses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Pinned neospice tests/circuits/rc_ac.cir file")
    raw = parser.parse_args().original.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != '9082a19d2b95ef812b199d22788f431f0a471ba6f6b436e3ce4c52f6b5537e9a':
        raise ValueError("Use the exact neospice rc_ac.cir from the pinned revision.")
    freq = np.array([100., 1000., 6000., 12000., 18000., 22000., 23268., 23900.])
    mapped = FS / np.pi * np.tan(np.pi * freq / FS)
    # Frozen independent equation: series R=1000 ohms, shunt C=1e-9 F; no model fitted to output.
    reference = 1 / (1 + 2j * np.pi * mapped * 1000 * 1e-9)

    def post(server, path, body):
        with closing(HTTPConnection(*server.server_address, timeout=10)) as client:
            client.request('POST', path, body, {'Content-Type': 'text/plain'})
            response=client.getresponse()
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
                assert data['graph']['native_spice']['source_sha256'] == digest
                assert [p['origin']['value_label'] for p in data['graph']['components']] == ['1k', '1n']
                status, code = post(server, mount + '/convert', data['netlist'].encode())
                assert status == 200, code
                exports.append(code)
        finally:
            server.shutdown()
            thread.join()
    assert len(exports) == 2 and exports[0] == exports[1]
    y, kernel = impulse(exports[0].decode())
    f_response = np.exp(-2j * np.pi * freq[:, None] * np.arange(len(y)) / FS) @ y
    if not np.isfinite(f_response).all():
        raise ValueError("Non-finite compiled response.")
    delta = errors(f_response, reference)
    # Use independent fixed R/C data for the simulator; no original uploaded card is executed.
    simulated = np.asarray(ac_responses(
        {'reference': '.netlist\nRref in out 1000\nCref out 0 0.000000001\n.end'}, mapped)['reference'])
    if not np.isfinite(simulated).all():
        raise ValueError("Non-finite ngspice reference.")
    spice_delta = errors(f_response, simulated)
    assert spice_delta['max_gain_db'] < .001 and spice_delta['max_phase_deg'] < .01, spice_delta
    assert delta['max_gain_db'] < .001 and delta['max_phase_deg'] < .01, delta
    # A wrong R (1.2k, leave C untouched) must cross the same thresholds.
    wrong = errors(f_response, 1 / (1 + 2j * np.pi * mapped * 1200 * 1e-9))
    assert wrong['max_gain_db'] > .1 and wrong['max_phase_deg'] > 1, wrong
    print(json.dumps({
        'input_sha256': digest, 'vult_sha256': sha256(exports[0]).hexdigest(),
        'compiled_kernel_sha256': kernel, 'routes': ['/', '/circuit2vult/'],
        'sample_rate_hz': FS, 'digital_frequencies_hz': freq.tolist(),
        'mapped_frequencies_hz': mapped.tolist(), 'errors': delta,
        'ngspice_errors': spice_delta, 'mutant_20_percent_wrong_r': wrong,
    }, indent=2))


if __name__ == '__main__':
    main()
