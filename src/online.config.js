// Firebase project of the online mode. Console > Project settings > Your apps > Web app > Config.
// These values are not secrets: every visitor's browser gets them. Access is limited by database.rules.json
// and by the list of allowed domains (Authentication > Settings). Never put a service-account key here.
// Empty = online mode is off; the game itself does not need it.
export default {
  apiKey: '',
  authDomain: '',
  databaseURL: '',
  projectId: '',
  appId: '',
};
