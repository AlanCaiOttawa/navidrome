#!/usr/bin/env python3
"""Patch only the RecentlyPlayed.jsx UI; no Go API/player rewrites."""
from pathlib import Path
import sys, shutil, datetime, re

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
target = root / 'ui' / 'src' / 'experimental' / 'RecentlyPlayed.jsx'
if not target.is_file():
    raise SystemExit('ERROR: Cannot find ' + str(target))
source = target.read_text(encoding='utf-8')
if 'const finishedButton = (item)' in source:
    raise SystemExit('Already installed: Finished toggle exists in RecentlyPlayed.jsx. No changes made.')
checks = [
    "import CheckCircleIcon from '@material-ui/icons/CheckCircle'",
    "import { choosePlayback, readState, removeRecentlyPlayed } from './api'",
    'const [removing, setRemoving] = useState(null)',
    '  const finishedBadge = (item) => item.finished ? (',
    '  const removeButton = (item) => <Button',
    '{playButton(item)}{removeButton(item)}',
    '{playButton(item)} {removeButton(item)}',
]
missing = [c for c in checks if source.count(c) != 1]
if missing:
    raise SystemExit('ERROR: Source does not match expected 5.20 RecentlyPlayed.jsx anchors: ' + repr(missing) + '. No changes made.')
s = source
s = s.replace("import CheckCircleIcon from '@material-ui/icons/CheckCircle'", "import CheckCircleIcon from '@material-ui/icons/CheckCircle'\nimport CheckCircleOutlineIcon from '@material-ui/icons/CheckCircleOutline'", 1)
s = s.replace('import { choosePlayback, readState, removeRecentlyPlayed } from \'./api\'', "import { choosePlayback, readState, removeRecentlyPlayed, setRecentlyPlayedFinished } from './api'", 1)
s = s.replace('  const [removing, setRemoving] = useState(null)', '  const [removing, setRemoving] = useState(null)\n  const [savingFinished, setSavingFinished] = useState(null)', 1)
new_logic = '''  // Manual override of the automatic last-song completion mark. This updates
  // only Finished, not the history entry or saved Resume position.
  const toggleFinished = async (item) => {
    if (savingFinished !== null || removing !== null) return
    const finished = !item.finished
    setSavingFinished(item.id)
    setError('')
    try {
      await setRecentlyPlayedFinished(type, item.id, finished)
      setItems((previous) => previous.map((entry) => entry.id === item.id
        ? { ...entry, finished } : entry))
    } catch (error) {
      setError(`Could not update Finished status: ${error?.message || String(error)}`)
    } finally { setSavingFinished(null) }
  }
  const finishedButton = (item) => <Button size="small"
    color={item.finished ? 'primary' : 'default'}
    startIcon={item.finished ? <CheckCircleIcon /> : <CheckCircleOutlineIcon />}
    disabled={savingFinished !== null || removing !== null}
    aria-pressed={!!item.finished}
    aria-label={`${item.finished ? 'Clear Finished' : 'Mark Finished'}: ${title(item)}`}
    onClick={() => toggleFinished(item)}>
    {savingFinished === item.id ? 'Saving...' : item.finished ? 'Clear Finished' : 'Mark Finished'}
  </Button>
'''
s=s.replace('  const finishedBadge = (item) => item.finished ? (', new_logic + '  const finishedBadge = (item) => item.finished ? (',1)
s=s.replace('{playButton(item)}{removeButton(item)}','{playButton(item)}{finishedButton(item)}{removeButton(item)}',1)
s=s.replace('{playButton(item)} {removeButton(item)}','{playButton(item)} {finishedButton(item)} {removeButton(item)}',1)
backup = target.with_suffix('.jsx.pre-finished-toggle-backup')
if backup.exists():
    backup = target.with_name('RecentlyPlayed.jsx.pre-finished-toggle-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '.bak')
shutil.copy2(target, backup)
target.write_text(s, encoding='utf-8', newline='\n')
print('Patched:', target)
print('Backup:', backup)
print('Only RecentlyPlayed.jsx was modified; existing server-side auto detection remains unchanged.')
