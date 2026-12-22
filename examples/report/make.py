import sys

sys.stdout.buffer.write(
    b'<testsuite tests="2"><testcase name="login"/>'
    b'<testcase name="cart"><failure>Expected 2\x1b[31m items</failure>'
    b'</testcase></testsuite>\n'
)
