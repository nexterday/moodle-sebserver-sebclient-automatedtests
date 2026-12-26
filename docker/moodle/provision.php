<?php
// Creates everything the tests need inside Moodle (users, course, quiz, web service).
// Runs once from the container entrypoint. Idempotent where possible.
// Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.

define('CLI_SCRIPT', true);
require('/var/www/html/config.php');
require_once($CFG->libdir . '/clilib.php');
require_once($CFG->libdir . '/accesslib.php');
require_once($CFG->libdir . '/enrollib.php');
require_once($CFG->dirroot . '/user/lib.php');
require_once($CFG->dirroot . '/course/lib.php');
require_once($CFG->dirroot . '/lib/externallib.php');
require_once($CFG->dirroot . '/webservice/lib.php');

function say(string $m): void { echo "[provision] $m\n"; }

\core\session\manager::set_user(get_admin());
$password = getenv('TEST_USER_PASSWORD') ?: 'Test-User-1!';
$out = ['created' => date('c')];

// ---------------------------------------------------------------------------
// 1. Web services
// ---------------------------------------------------------------------------
set_config('enablewebservices', 1);
set_config('enablemobilewebservice', 1);
set_config('webserviceprotocols', 'rest');
set_config('allowframembedding', 1);
// Allow SEB-style launch in plain HTTP test setups.
set_config('cookiesecure', 0);
// The tests read courses, quizzes and attempts through the service of the Moodle App, because the one of the plugin has only its own functions.
$DB->set_field('external_services', 'enabled', 1, ['shortname' => 'moodle_mobile_app']);
say('Web services and REST protocol enabled.');

// ---------------------------------------------------------------------------
// 2. Users
// ---------------------------------------------------------------------------
function ensure_user(string $username, string $first, string $last, string $password): stdClass {
    global $DB, $CFG;
    if ($u = $DB->get_record('user', ['username' => $username, 'mnethostid' => $CFG->mnet_localhost_id])) {
        return $u;
    }
    $user = new stdClass();
    $user->username = $username;
    $user->password = hash_internal_user_password($password);
    $user->firstname = $first;
    $user->lastname = $last;
    $user->email = $username . '@example.test';
    $user->confirmed = 1;
    $user->auth = 'manual';
    $user->mnethostid = $CFG->mnet_localhost_id;
    $user->lang = 'en';
    $user->id = user_create_user($user, false, false);
    say("Created user $username");
    return $DB->get_record('user', ['id' => $user->id], '*', MUST_EXIST);
}

$teacher  = ensure_user('teacher1', 'Anna', 'Schmidt', $password);
$student  = ensure_user('student1', 'Lena', 'Hoffmann', $password);
$student2 = ensure_user('student2', 'Jonas', 'Weber', $password);
$sebws    = ensure_user('sebserver_ws', 'SEB', 'Server', $password . 'ws');

// ---------------------------------------------------------------------------
// 3. Web service role + user + token for SEB Server
// ---------------------------------------------------------------------------
$syscontext = context_system::instance();
$roleid = $DB->get_field('role', 'id', ['shortname' => 'sebserverws']);
if (!$roleid) {
    $roleid = create_role('SEB Server web service', 'sebserverws', 'Role used by SEB Server through the REST API', 'editingteacher');
    set_role_contextlevels($roleid, [CONTEXT_SYSTEM, CONTEXT_COURSECAT, CONTEXT_COURSE, CONTEXT_MODULE]);
    say('Created role sebserverws');
}
$caps = [
    'webservice/rest:use', 'moodle/course:view', 'moodle/course:update', 'moodle/course:viewhiddencourses',
    'mod/quiz:view', 'moodle/user:viewdetails', 'moodle/user:viewhiddendetails', 'moodle/course:useremail',
    'moodle/user:update', 'moodle/backup:backupcourse', 'moodle/backup:backupsection',
    'moodle/backup:backuptargetimport', 'moodle/backup:configure', 'moodle/backup:downloadfile',
    'moodle/restore:uploadfile', 'moodle/backup:backupactivity', 'moodle/course:viewhiddenactivities',
    'mod/quiz:manage', 'mod/quiz:preview', 'moodle/course:managefiles', 'moodle/course:managegroups',
    'moodle/course:viewparticipants', 'report/participation:view',
    'quizaccess/sebserver:managesebserverconnection', 'quizaccess/sebserver:canusesebserver',
    'quizaccess/sebserver:candeletesebserver', 'quizaccess/sebserver:sebserverautologinlink',
];
$missing = [];
foreach ($caps as $cap) {
    if (!get_capability_info($cap)) { $missing[] = $cap; continue; }
    assign_capability($cap, CAP_ALLOW, $roleid, $syscontext->id, true);
}
if ($missing) {
    say('WARNING: these capabilities do not exist in this Moodle (plugin version differences): ' . implode(', ', $missing));
}
role_assign($roleid, $sebws->id, $syscontext->id);

// Teachers need to use the plugin in quiz settings.
$teacherrole = $DB->get_record('role', ['shortname' => 'editingteacher'], '*', MUST_EXIST);
foreach (['quizaccess/sebserver:canusesebserver', 'quizaccess/sebserver:candeletesebserver',
          'quizaccess/sebserver:sebserverautologinlink'] as $cap) {
    if (get_capability_info($cap)) {
        assign_capability($cap, CAP_ALLOW, $teacherrole->id, $syscontext->id, true);
    }
}

// The plugin ships an external service; if the shortname differs, take any service of the plugin.
$service = $DB->get_record('external_services', ['shortname' => 'SEB-Server-Webservice'])
    ?: $DB->get_record_select('external_services', "component = 'quizaccess_sebserver'", [], '*', IGNORE_MULTIPLE);
if (!$service) {
    fwrite(STDERR, "[provision] ERROR: The SEB Server web service was not found. Is the plugin installed in mod/quiz/accessrule/sebserver and was the Moodle upgrade run?\n");
    exit(2);
}
$DB->set_field('external_services', 'enabled', 1, ['id' => $service->id]);
$DB->set_field('external_services', 'restrictedusers', 1, ['id' => $service->id]);
$DB->set_field('external_services', 'downloadfiles', 1, ['id' => $service->id]);
$DB->set_field('external_services', 'uploadfiles', 1, ['id' => $service->id]);
$webservicemanager = new webservice();
if (!$webservicemanager->get_ws_authorised_user($service->id, $sebws->id)) {
    $record = new stdClass();
    $record->externalserviceid = $service->id;
    $record->userid = $sebws->id;
    $webservicemanager->add_ws_authorised_user($record);
}
$token = null;
$existing = $DB->get_record('external_tokens', ['userid' => $sebws->id, 'externalserviceid' => $service->id], '*', IGNORE_MULTIPLE);
if ($existing) {
    $token = $existing->token;
} else {
    $token = \core_external\util::generate_token(EXTERNAL_TOKEN_PERMANENT, $service, $sebws->id, $syscontext);
}
say("Web service '{$service->shortname}' ready, token created.");
$out['webservice'] = [
    'service' => $service->shortname, 'username' => 'sebserver_ws',
    'password' => $password . 'ws', 'token' => $token,
];

// ---------------------------------------------------------------------------
// 4. Course
// ---------------------------------------------------------------------------
$cfg = is_readable('/state/e2e-course.json') ? (json_decode(file_get_contents('/state/e2e-course.json'), true) ?: []) : [];
$fullname  = $cfg['fullname']  ?? 'Analysis I (E2E)';
$shortname = $cfg['shortname'] ?? 'E2E101';
$quizname  = $cfg['quiz_name'] ?? 'Probeklausur Analysis I';
$pages     = $cfg['pages'] ?? [['truefalse'], ['multichoice'], ['shortanswer', 'numerical'], ['essay'], ['multichoice', 'truefalse']];

$course = $DB->get_record('course', ['shortname' => $shortname]);
if (!$course) {
    $course = create_course((object)[
        'fullname' => $fullname, 'shortname' => $shortname, 'category' => 1,
        'format' => 'topics', 'numsections' => 1, 'visible' => 1,
    ]);
    say("Created course $shortname");
}
$manual = enrol_get_plugin('manual');
$instance = $DB->get_record('enrol', ['courseid' => $course->id, 'enrol' => 'manual'], '*', MUST_EXIST);
$studentrole = $DB->get_field('role', 'id', ['shortname' => 'student']);
$manual->enrol_user($instance, $teacher->id, $teacherrole->id);
$manual->enrol_user($instance, $student->id, $studentrole);
$manual->enrol_user($instance, $student2->id, $studentrole);
$manual->enrol_user($instance, $sebws->id, $teacherrole->id);

// ---------------------------------------------------------------------------
// 5. Quiz with one or more questions per page
// ---------------------------------------------------------------------------
foreach ([$CFG->dirroot . '/vendor/autoload.php', dirname($CFG->dirroot) . '/vendor/autoload.php'] as $autoload) {
    if (is_readable($autoload)) {
        require_once($autoload);
        break;
    }
}
require_once($CFG->libdir . '/testing/generator/lib.php');
$generator = new testing_data_generator();
$qgen = $generator->get_plugin_generator('core_question');
$quizgen = $generator->get_plugin_generator('mod_quiz');

$coursecontext = context_course::instance($course->id);
$quiz = $DB->get_record('quiz', ['course' => $course->id, 'name' => $quizname]);
if (!$quiz) {
    $quiz = $quizgen->create_instance([
        'course' => $course->id, 'name' => $quizname,
        'timeopen' => time() - 3600, 'timeclose' => time() + 365 * 86400, 'grade' => 10, 'sumgrades' => 0,
        'questionsperpage' => 0, 'navmethod' => 'free', 'attempts' => 0,
        'preferredbehaviour' => 'deferredfeedback',
    ]);
    say("Created quiz '$quizname'");

    $cat = $qgen->create_question_category(['contextid' => $coursecontext->id]);
    $types = [
        'truefalse'   => ['truefalse', null],
        'multichoice' => ['multichoice', 'one_of_four'],
        'shortanswer' => ['shortanswer', 'frogtoad'],
        'numerical'   => ['numerical', null],
        'essay'       => ['essay', 'plain'],
    ];
    $pageno = 0;
    foreach ($pages as $page) {
        $pageno++;
        foreach ($page as $type) {
            [$qtype, $variant] = $types[$type] ?? $types['truefalse'];
            $q = $qgen->create_question($qtype, $variant, ['category' => $cat->id]);
            if (function_exists('quiz_add_quiz_question')) {
                quiz_add_quiz_question($q->id, $quiz, $pageno);
            } else if (class_exists('\mod_quiz\quiz_settings') && method_exists('\mod_quiz\quiz_settings', 'create')) {
                // Moodle 5.x: structure API.
                $settings = \mod_quiz\quiz_settings::create($quiz->id);
                $structure = $settings->get_structure();
                $structure->add_question_to_quiz($q->id, $pageno);   // best effort across versions
            } else {
                fwrite(STDERR, "[provision] ERROR: cannot add questions to a quiz in this Moodle version. See docs/08-troubleshooting.md.\n");
                exit(3);
            }
        }
    }
    if (class_exists('\mod_quiz\quiz_settings')) {
        \mod_quiz\quiz_settings::create($quiz->id)->get_grade_calculator()->recompute_quiz_sumgrades();
    } else {
        quiz_update_sumgrades($quiz);
    }
}
$cm = get_coursemodule_from_instance('quiz', $quiz->id, $course->id, false, MUST_EXIST);
$out['course'] = ['id' => (int)$course->id, 'shortname' => $shortname];
$out['quiz'] = ['id' => (int)$quiz->id, 'cmid' => (int)$cm->id, 'name' => $quizname, 'pages' => count($pages)];
$out['users'] = ['teacher' => 'teacher1', 'student' => 'student1', 'student2' => 'student2', 'password' => $password];

@mkdir('/state', 0777, true);
file_put_contents('/state/moodle-provision.json', json_encode($out, JSON_PRETTY_PRINT));
say('Wrote /state/moodle-provision.json');
purge_all_caches();
