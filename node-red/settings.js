const fs = require("fs");
const bcrypt = require("/usr/src/node-red/node_modules/bcryptjs");

function secret(path) {
    const value = fs.readFileSync(path, "utf8").trim();
    if (!value) throw new Error("Required local secret is empty: " + path);
    return value;
}

module.exports = {
    uiPort: 1880,
    flowFile: "d3-paper-controls.json",
    credentialSecret: secret("/run/secrets/node_red_credential_secret"),
    adminAuth: {
        type: "credentials",
        users: [{
            username: "operator",
            password: bcrypt.hashSync(secret("/run/secrets/node_red_admin_password"), 10),
            permissions: "*"
        }]
    },
    functionGlobalContext: {
        workerApiToken: secret("/run/secrets/worker_api_token")
    },
    contextStorage: {
        default: { module: "localfilesystem" }
    },
    editorTheme: { projects: { enabled: false } },
    logging: { console: { level: "info", metrics: false, audit: false } }
};
