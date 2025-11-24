import argparse as ap
import matplotlib.pyplot as plt
from construct import Struct, Int, GreedyRange
from numpy import arange
import pathlib


trigger_row = Struct(
	'log_time'          / Int,
	'abs_row'           / Int,
	'trig_start_time'   / Int,
	'trig_end_time'     / Int,
	'trig_elapsed_time' / Int,
	'peak_sig2'         / Int,
	'channel_id'        / Int,
)

trigger_ldt = GreedyRange(trigger_row)

if __name__ == '__main__':
	parser = ap.ArgumentParser(description='Print details of trigger(s) from an LDT file.')
	parser.add_argument('input', type=ap.FileType('rb'), help='Path to input LDT file.')
	
	args = parser.parse_args()

	path = pathlib.Path(args.input.name).parent.resolve()
	ldt_bytes = args.input.read()
	triggers = trigger_ldt.parse(ldt_bytes)

	print()
	for trigger in triggers:
		print('Row = {}'.format(trigger.abs_row))
		print('OBC Log Time = {}'.format(trigger.log_time))
		print('Trigger Start Time (Coarse) = {} seconds'.format(trigger.trig_start_time))
		print('Trigger End Time (Coarse) = {} seconds'.format(trigger.trig_end_time))
		print('Trigger Elapsed Time (Seconds) = {} milliseconds / {} seconds'.format(trigger.trig_elapsed_time, trigger.trig_elapsed_time/1000))
		print('Peak Sig^2 = {}'.format(trigger.peak_sig2))
		print('Channel ID to which 16Ch and SumCh TTE data has been protected = {} and {}'.format(trigger.channel_id, trigger.channel_id + 1))
		print()





