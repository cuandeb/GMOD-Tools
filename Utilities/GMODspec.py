import argparse as ap
import matplotlib.pyplot as plt
from construct import BitStruct, BitsInteger, Short, Int, Bytewise, Array, Int16ul, GreedyRange
from numpy import arange
import pathlib


spectrum_row = BitStruct(
	'log_time'    / Bytewise(Int),
	'abs_row'     / Bytewise(Int),
	'start_time'  / Bytewise(Int),
	'integration' / Bytewise(Short),
	'start_bin'   / BitsInteger(12),
	'bin_size'    / BitsInteger(4),
	'bins'        / Bytewise(Array(240, Int16ul)),
)

spectrum_ldt = GreedyRange(spectrum_row)

def plot_spectrum(spec, folder):
	plt.clf()
	real_bin_size = spec.bin_size + 1
	xaxis = arange(spec.start_bin+real_bin_size/2, spec.start_bin+(real_bin_size*len(spec.bins)), real_bin_size)
	plt.step(xaxis, spec.bins, where='mid')
	plt.xlabel('Channel')
	plt.ylabel('Counts')
	plt.title('GMOD Spectrum - Row: {}, Start Time: {}, Integration: {}s'.format(spec.abs_row, spec.start_time, spec.integration))
	plt.tight_layout()
	filename = 'GMOD_Spec_{}_{}.pdf'.format(spec.abs_row, spec.log_time)
	plot_file = folder / filename
	plt.savefig(plot_file)
	plt.clf()


if __name__ == '__main__':
	parser = ap.ArgumentParser(description='Generate spectr(um/a) from an LDT file.')
	parser.add_argument('input', type=ap.FileType('rb'), help='Path to input LDT file.')
	parser.add_argument('--folder', action='store_true', help='Create a folder for spectra. Will be ignored if LDT only contains one spectrum.')

	args = parser.parse_args()

	path = pathlib.Path(args.input.name).parent.resolve()
	ldt_bytes = args.input.read()
	spectra = spectrum_ldt.parse(ldt_bytes)

	if args.folder:
		if len(spectra) > 1:
			foldername = 'GMOD_Spec_Rows_{}-{}'.format(spectra[0].abs_row, spectra[-1].abs_row)
			path = path / foldername
			print('Spectra will be plotted in folder: {}'.format(path))
			path.mkdir(exist_ok=True)
		else:
			print('LDT only contains one spectrum so no folder will be created.')

	if len(spectra) > 1:
		print('Plotting spectra...')
		for spec in spectra:
			print('  {}'.format(spec.abs_row))
			plot_spectrum(spec, path)
	else:
		print('Plotting spectrum {}...'.format(spectra[0].abs_row))
		plot_spectrum(spectra[0], path)

	print('Done.')

