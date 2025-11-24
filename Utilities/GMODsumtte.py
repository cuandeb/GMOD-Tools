import argparse as ap
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from construct import Struct, BitStruct, BitsInteger, Int, Bytewise, Array, GreedyRange
import numpy as np
import pathlib
from dataclasses import dataclass

sum_tte = BitStruct(
    'fine_time'  / Bytewise(Int),
    #'sum_flags'  / BitsInteger(4),
    'sum_pad'    / BitsInteger(1),
    'sum_tflag'  / BitsInteger(1),
    'sum_ttype'  / BitsInteger(2),
    'sum_adc'    / BitsInteger(12),
    #'temp_flags' / BitsInteger(4),
    'temp_pad'   / BitsInteger(1),
    'temp_tflag' / BitsInteger(1),
    'temp_ttype' / BitsInteger(2),
    'temp_adc'   / BitsInteger(12),
)

sum_page = Struct(
    'coarse_time' / Int,
    'ttes'        / Array(31, sum_tte),
    'checksum'    / Int,
)

sum_row = Struct(
    'log_time' / Int,
    'row_id'   / Int,
    'pages'    / Array(16, sum_page),
)

sum_tte_ldt = GreedyRange(sum_row)

INT_TRIG = 1

@dataclass
class TTE:
	abs_row: int
	time_us: int
	sum_tflag: int
	sum_ttype: int
	sum_adc: int
	temp_tflag: int
	temp_ttype: int
	temp_adc: int


def process_ttes(ldt_bytes, start=None, stop=None):
	TTEs = []
	last_fine = 0
	wrap_boost = 0
	rows = sum_tte_ldt.parse(ldt_bytes)

	for row in rows:
		for page in row.pages:
			coarse_time = page.coarse_time
			for tte in page.ttes:
				this_fine = tte.fine_time
				if this_fine < last_fine:
					# Assume just one wrap occurred. This is really bad, and it is possible to do much better time validation.
					wrap_boost += 4294967296
				last_fine = this_fine
				adjusted_fine = this_fine + wrap_boost
				if start:
					if adjusted_fine < start:
						continue
				if stop:
					if adjusted_fine > stop:
						continue
				TTEs.append(TTE(row.row_id, adjusted_fine, tte.sum_tflag, tte.sum_ttype, tte.sum_adc, tte.temp_tflag, tte.temp_ttype, tte.temp_adc))
	return TTEs


def plot_lightcurve(TTEs, folder, bin_width=1000, trig_types=False):
	plt.clf()
	times = [TTE.time_us/1e6 for TTE in TTEs]
	bins = np.arange(times[0], times[-1], bin_width/1000)
	if trig_types:
		int_times = [TTE.time_us/1e6 for TTE in TTEs if TTE.sum_ttype == INT_TRIG]
		int_hist, bin_edges = np.histogram(int_times, bins)
		ext_times = [TTE.time_us/1e6 for TTE in TTEs if TTE.sum_ttype != INT_TRIG]
		ext_hist, bin_edges = np.histogram(ext_times, bins)
		plt.step(bin_edges[:-1], int_hist, where='post', label = 'Internal')
		plt.step(bin_edges[:-1], ext_hist, where='post', label = 'External')
		plt.legend()
	else:
		hist, bin_edges = np.histogram(times, bins)
		plt.step(bin_edges[:-1], hist, where='post')
	plt.xlabel('Time')
	plt.ylabel('Counts')
	plt.title('GMOD Light-curve, Bins: {}ms'.format(bin_width))
	plt.tight_layout()
	filename = 'GMOD_LC_Sum_{}-{}.pdf'.format(TTEs[0].abs_row, TTEs[-1].abs_row)
	plot_file = folder / filename
	plt.savefig(plot_file)
	plt.clf()
	print('  Light-curve saved to {}'.format(filename))



def to_hex(x, pos):
    return '%x' % int(x)

fmt = ticker.FuncFormatter(to_hex)

def plot_temperature(TTEs, folder, first=False, thex=False):
	plt.clf()
	times = [TTE.time_us/1e6 for TTE in TTEs]
	temps = [TTE.temp_adc for TTE in TTEs]

	if first:
		times = times[::31]
		temps = temps[::31]

	plt.step(times, temps, where='post')
	plt.xlabel('Time')
	plt.ylabel('Temperature (ADC)')
	plt.title('GMOD SiPM Array Temperature')

	if thex:
		axes = plt.gca()
		axes.get_yaxis().set_major_locator(ticker.MultipleLocator(1))
		axes.get_yaxis().set_major_formatter(fmt)

	plt.tight_layout()
	filename = 'GMOD_Temperature_{}-{}.pdf'.format(TTEs[0].abs_row, TTEs[-1].abs_row)
	plot_file = folder / filename
	plt.savefig(plot_file)
	plt.clf()
	print('  Temperature saved to {}'.format(filename))



def plot_spectrum(TTEs, folder, bin_width=1, trig_types=False):
	plt.clf()
	bins = np.arange(0, 4096, bin_width)
	if trig_types:
		int_channels = [TTE.sum_adc for TTE in TTEs if TTE.sum_ttype == INT_TRIG]
		int_hist, bin_edges = np.histogram(int_channels, bins)
		ext_channels = [TTE.sum_adc for TTE in TTEs if TTE.sum_ttype != INT_TRIG]
		ext_hist, bin_edges = np.histogram(ext_channels, bins)
		plt.step(bin_edges[:-1], int_hist, where='post', label = 'Internal')
		plt.step(bin_edges[:-1], ext_hist, where='post', label = 'External')
		plt.legend()
	else:
		channels = [TTE.sum_adc for TTE in TTEs]
		hist, bin_edges = np.histogram(channels, bins)
		plt.step(bin_edges[:-1], hist, where='post')
	plt.xlabel('Channel')
	plt.ylabel('Counts')
	#plt.ylim([-3,30])
	plt.title('GMOD Spectrum')
	plt.tight_layout()
	filename = 'GMOD_Spec_Sum_{}-{}.pdf'.format(TTEs[0].abs_row, TTEs[-1].abs_row)
	plot_file = folder / filename
	#plt.show()
	plt.savefig(plot_file)
	plt.clf()
	print('  Spectrum saved to {}'.format(filename))


if __name__ == '__main__':
	parser = ap.ArgumentParser(description='Generate a light-curve and/or a spectrum from a sum TTE LDT file.')
	parser.add_argument('input', type=ap.FileType('rb'), help='Path to input LDT file.')
	parser.add_argument('--lc', action='store_true', help='Generate a light-curve.')
	parser.add_argument('--spec', action='store_true', help='Generate a spectrum.')
	parser.add_argument('--temp', action='store_true', help='Generate a temperature plot.')
	parser.add_argument('--types', action='store_true', help='Separate different trigger types.')
	parser.add_argument('--lcbin', type=int, default=1000, help='Specify light-curve bin in ms.')
	parser.add_argument('--specbin', type=int, default=1, help='Specify spectrum bin width in channels.')
	parser.add_argument('--ft', action='store_true', help='Only plot the first temperature in each page.')
	parser.add_argument('--hex', action='store_true', help='Use hex for the temperature Y-axis.')
	parser.add_argument('--start', type=int, help='Specify start time in micro-seconds.')
	parser.add_argument('--stop', type=int, help='Specify stop time in micro-seconds.')


	args = parser.parse_args()

	if not (args.lc or args.spec or args.temp):
		parser.error('At least one of --lc, --spec, or --temp required.')

	path = pathlib.Path(args.input.name).parent.resolve()

	ldt_bytes = args.input.read()
	TTEs = process_ttes(ldt_bytes, args.start, args.stop)

	if args.lc:
		print('Generating light-curve...')
		plot_lightcurve(TTEs, path, bin_width = args.lcbin, trig_types = args.types)

	if args.spec:
		print('Generating spectrum...')
		plot_spectrum(TTEs, path, bin_width = args.specbin, trig_types = args.types)

	if args.temp:
		print('Generating temperature plot...')
		plot_temperature(TTEs, path, first = args.fpt, thex = args.hex)

	print('Done.')





