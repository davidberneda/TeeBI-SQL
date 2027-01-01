<?php
header('Content-Type: application/json');
header('Cache-Control: no-store');
$kind = $_GET['kind'] ?? '';
$min = $_GET['min'] ?? '';
if ($_SERVER['REQUEST_METHOD'] !== 'GET' || array_diff(array_keys($_GET), ['kind','min'])
    || !in_array($kind, ['csv','json','xlsx','xml','join','restaurants','files'], true)
    || !is_string($min) || !preg_match('/^[0-9]{1,3}$/D', $min)) {
    http_response_code(400);
    exit('{}');
}
$root = '/home/david/teebi-sql-demo';
$process = proc_open(['/usr/bin/timeout','4','/usr/bin/python3','-I','-B',
    $root.'/site/worker.py', $kind, $min], [1 => ['pipe','w']], $pipes, $root);
if ($process) {
    $result = stream_get_contents($pipes[1]);
    fclose($pipes[1]);
    if (proc_close($process) === 0 && json_decode($result)) {
        exit($result);
    }
}
http_response_code(503);
echo '{}';
