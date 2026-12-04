function d = data_session_dir(name, day, round)
%DATA_SESSION_DIR  Folder of one data-collection session.
%
%   Every time data is collected it goes in its own folder, named by the
%   day the collection started and what was recorded. The first round of
%   the lab is in ../Data/Round1:
%
%     2026-11-17_Calibrate_Sweep    duty sweeps at 2 kHz, one run at 100 %
%     2026-11-18_Noload             no-load duty sweeps and steps, 100 Hz to 20 kHz
%     2026-11-18_Stall              stall force and current
%     2026-11-19_ADC_Calibrate      current sensor against the ammeter, two sets
%     2026-11-20_Bipolar            bipolar duty sweep, 5 Hz to 20 kHz
%     2026-11-20_LAP_SM_Compare     sign-magnitude against locked anti-phase
%
%   Later rounds repeat those collections, each round in its own folder:
%   ../Data/Round2/<date>_<name>, ../Data/Round3/<date>_<name>, ...
%
%   d = data_session_dir('Bipolar', '2026-11-20') returns the path of that
%   first-round session, ../Data/Round1/2026-11-20_Bipolar. The analysis scripts use this for their default
%   folder.
%
%   d = data_session_dir('Bipolar', '2026-11-21', 2) returns the path of a
%   second-round session, ../Data/Round2/2026-11-21_Bipolar.
%
%   d = data_session_dir('Bipolar') is where a recording made now goes:
%   today's date, in the round being recorded (RECORDING_ROUND below). The
%   recording scripts use this, so a new collection starts a new folder
%   (runs made on the same day share it). The folder is not created here.

RECORDING_ROUND = 2;   % round that new recordings belong to

recordingNow = nargin < 2 || isempty(day);
if recordingNow, day = char(datetime('today', 'Format', 'yyyy-MM-dd')); end
if nargin < 3 || isempty(round)
    if recordingNow, round = RECORDING_ROUND; else, round = 1; end
end

d = fullfile(fileparts(mfilename('fullpath')), '..', 'Data');
d = fullfile(d, sprintf('Round%d', round));
d = fullfile(d, [char(day) '_' char(name)]);
end
