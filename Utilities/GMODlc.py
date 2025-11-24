import argparse as ap
import matplotlib.pyplot as plt
from construct import Struct, Short, Int, Array, Int16ul, GreedyRange
from numpy import arange
import pathlib


lightcurve_row = Struct(
	'log_time'        / Int,
	'abs_row'         / Int,
	'start_time'      / Int,
	'start_time_ms'   / Short,
	'bin_size_ms'     / Short,
	'bins'            / Array(1000, Int16ul),
)

lightcurve_ldt = GreedyRange(lightcurve_row)

def plot_lightcurve(lc, folder):
	plt.clf()
	bin_size_s = lc.bin_size_ms/1000
	start_time = lc.start_time + (lc.start_time_ms/1000)
	xaxis = arange(0, (bin_size_s)*len(lc.bins), bin_size_s)
	plt.step(xaxis, lc.bins, where='mid')
	plt.xlabel('Time')
	plt.ylabel('Counts')
	plt.title('GMOD Light-curve - Row: {}, Start Time: {}, Bins: {}ms'.format(lc.abs_row, start_time, lc.bin_size_ms))
	plt.tight_layout()
	filename = 'GMOD_LC_{}_{}.pdf'.format(lc.abs_row, lc.log_time)
	plot_file = folder / filename
	plt.savefig(plot_file)
	plt.clf()



if __name__ == '__main__':
	parser = ap.ArgumentParser(description='Generate light-curve(s) from an LDT file.')
	parser.add_argument('input', type=ap.FileType('rb'), help='Path to input LDT file.')
	parser.add_argument('--folder', action='store_true', help='Create a folder for light-curves. Will be ignored if LDT only contains one light-curve.')

	args = parser.parse_args()

	path = pathlib.Path(args.input.name).parent.resolve()
	ldt_bytes = args.input.read()
	lightcurves = lightcurve_ldt.parse(ldt_bytes)

	if args.folder:
		if len(lightcurves) > 1:
			foldername = 'GMOD_LC_Rows_{}-{}'.format(lightcurves[0].abs_row, lightcurves[-1].abs_row)
			path = path / foldername
			print('Light-curves will be plotted in folder: {}'.format(path))
			path.mkdir(exist_ok=True)
		else:
			print('LDT only contains one light-curve so no folder will be created.')

	if len(lightcurves) > 1:
		print('Plotting light-curves...')
		for lc in lightcurves:
			print('  {}'.format(lc.abs_row))
			plot_lightcurve(lc, path)
	else:
		print('Plotting light-curve {}...'.format(lightcurves[0].abs_row))
		plot_lightcurve(lightcurves[0], path)

	print('Done.')





