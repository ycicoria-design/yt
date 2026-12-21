/**
 * Palm Rewards — phone-authorized Google Apps Script YouTube uploader.
 * Runs in Google's cloud, no PC, no OAuth credentials pasted into chats or repositories.
 * PRIVATE-by-default, roughly one upload every 20 minutes (when queue has approved files).
 *
 * INSTALL:
 * 1. New project at script.google.com, paste this as Code.gs.
 * 2. Services (+) > YouTube Data API v3 > Add.
 * 3. Run setupPalmUploader and approve Google Drive + YouTube permissions.
 * 4. Open the new "PalmRewards_ReadyForYouTube" folder in Google Drive, add MP4s
 *    and optional matching .json manifests. The script uses a video only if
 *    it has a corresponding .json manifest with "reviewed": true.
 *
 * Default is private, not an automated public-release service.
 */
const PR = {
  channelId: 'UCkTL2aoPtLohMBKpbcFRn9w',
  queueName: 'PalmRewards_ReadyForYouTube',
  archiveName: 'PalmRewards_UploadedToYouTube',
  maxBytes: 40 * 1024 * 1024,
  maxDailyAttempts: 72,
  privacy: 'private'
};

function setupPalmUploader() {
  const channels = YouTube.Channels.list('snippet', {mine: true}).items || [];
  if (!channels.some(c => c.id === PR.channelId)) {
    throw new Error('Wrong YouTube channel. Sign into @palmrewards and grant permissions. Found: ' +
      channels.map(c => c.snippet.title + ' [' + c.id + ']').join(', '));
  }
  const sp = PropertiesService.getScriptProperties();
  sp.setProperty('PR_QUEUE', getOrCreateFolder_(PR.queueName).getId());
  sp.setProperty('PR_ARCHIVE', getOrCreateFolder_(PR.archiveName).getId());
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'uploadNextPalmPrivate')
    .forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('uploadNextPalmPrivate').timeBased().everyMinutes(20).create();
  Logger.log('Connected to Palm Rewards. Google Drive queue: https://drive.google.com/drive/u/0/folders/' +
    sp.getProperty('PR_QUEUE'));
  Logger.log('Automatic uploads are PRIVATE and occur only for MP4s with reviewed=true in matching JSON.');
}

function uploadNextPalmPrivate() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(3000)) return;
  try {
    const channels = YouTube.Channels.list('snippet', {mine: true}).items || [];
    if (!channels.some(c => c.id === PR.channelId)) throw new Error('Wrong YouTube channel. Stopping uploads.');
    const sp = PropertiesService.getScriptProperties();
    const folderId = sp.getProperty('PR_QUEUE');
    if (!folderId) throw new Error('Run setupPalmUploader first.');
    const folder = DriveApp.getFolderById(folderId);
    const today = Utilities.formatDate(new Date(), 'America/Los_Angeles', 'yyyyMMdd');
    const key = 'PR_DAILY_' + today;
    const total = Number(sp.getProperty(key) || '0');
    if (total >= PR.maxDailyAttempts) { Logger.log('Local daily cap reached.'); return; }

    const files = folder.getFiles();
    while (files.hasNext()) {
      const file = files.next();
      if (!/\.mp4$/i.test(file.getName())) continue;
      const statusKey = 'PR_VIDEO_' + file.getId();
      if (sp.getProperty(statusKey)) continue;
      if (file.getSize() <= 0 || file.getSize() > PR.maxBytes) {
        Logger.log('Skipping size outside 0–40MB: ' + file.getName());
        continue;
      }
      const manifestName = file.getName().replace(/\.mp4$/i, '.json');
      const sidecars = folder.getFilesByName(manifestName);
      if (!sidecars.hasNext()) {
        Logger.log('Skipping unreviewed video (no matching JSON): ' + file.getName());
        continue;
      }
      let manifest;
      try { manifest = JSON.parse(sidecars.next().getBlob().getDataAsString()); }
      catch (err) { Logger.log('Bad JSON sidecar for ' + file.getName()); continue; }
      if (manifest.reviewed !== true) {
        Logger.log('Waiting for review flag: ' + file.getName());
        continue;
      }

      const slug = file.getName().replace(/\.mp4$/i, '').replace(/[^a-z0-9-]/gi, '-').toLowerCase();
      const creditText = (manifest.credits || []).map(c =>
        'Video: ' + (c.photographer || 'Creator') + ' — ' + (c.source || '')).join('\n');
      const description = [
        'Explore free-to-join Palm Rewards:',
        'https://palmrewards.com/signup?utm_source=youtube&utm_medium=video&utm_campaign=palm_rewards&utm_content=' + slug,
        '', 'Check regional eligibility, provider task rules and reward availability.',
        'Rewards are not guaranteed. Complete only qualifying, verified offers.', '', creditText,
        '', '#PalmRewards #EarnMoney #Shorts'
      ].join('\n');
      const resource = {
        snippet: {
          title: String(manifest.title || slug).slice(0, 100),
          description: description.slice(0, 4900),
          categoryId: '22',
          tags: ['PalmRewards','EarnMoney','Shorts']
        },
        status: {privacyStatus: PR.privacy, selfDeclaredMadeForKids: false}
      };
      // Mark PENDING *before* API call. Errors require human reconciliation and never auto-retry.
      // This prevents an ambiguous YouTube response from silently duplicating a video.
      sp.setProperty(statusKey, 'PENDING_' + new Date().toISOString());
      sp.setProperty(key, String(total + 1));
      try {
        const result = YouTube.Videos.insert(resource, 'snippet,status', file.getBlob());
        if (!result || !result.id) throw new Error('YouTube returned no video ID.');
        sp.setProperty(statusKey, result.id);
        const archive = DriveApp.getFolderById(sp.getProperty('PR_ARCHIVE'));
        file.moveTo(archive);
        Logger.log('UPLOADED PRIVATE https://www.youtube.com/watch?v=' + result.id);
      } catch (err) {
        sp.setProperty(statusKey, 'REVIEW_ERROR_' + String(err).slice(0, 150));
        Logger.log('Upload ambiguous or failed. Do not retry without checking YouTube: ' + err);
      }
      return;  // Exactly one video per scheduled execution.
    }
    Logger.log('No new reviewed MP4s in queue.');
  } finally {
    lock.releaseLock();
  }
}

function getOrCreateFolder_(name) {
  const iterator = DriveApp.getFoldersByName(name);
  return iterator.hasNext() ? iterator.next() : DriveApp.createFolder(name);
}
