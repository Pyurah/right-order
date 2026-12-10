"""Browser acceptance tests. Install playwright & Chromium to run. No paid calls."""
import json,threading,unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from pathlib import Path
import server
from playwright.sync_api import sync_playwright
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=cls.http.serve_forever,daemon=True).start();cls.url='http://127.0.0.1:'+str(cls.http.server_port)
        cls.p=sync_playwright().start();import os;exe=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None);cls.browser=cls.p.chromium.launch(executable_path=exe,args=['--no-sandbox','--disable-dev-shm-usage'])
    @classmethod
    def tearDownClass(cls):cls.browser.close();cls.p.stop();cls.http.shutdown();cls.http.server_close()
    def setUp(self):self.page=self.browser.new_page(viewport={'width':390,'height':844});self.page.add_init_script("try{localStorage.setItem('right-order-acknowledged','1')}catch(e){}");self.errors=[];self.page.on('pageerror',lambda e:self.errors.append(str(e)));self.page.goto(self.url);self.page.get_by_role('heading',name='Think a hard case through').wait_for()
    def tearDown(self):self.assertEqual(self.errors,[]);self.page.close()
    def test_mobile_example(self):
        p=self.page;p.get_by_role('button',name='See a worked example').click();p.get_by_role('heading',name='Compare your reasoning.').wait_for();p.get_by_role('heading',name='Primary-text evidence').wait_for();self.assertIn('fixed',p.locator('main').inner_text());self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'),391);self.assertGreater(len(p.locator('.relation').all()),0)
        p.locator('#share-text').fill('Edited summary for Discord');
        with p.expect_download() as dl:p.get_by_role('button',name='Export text').click()
        self.assertEqual(dl.value.suggested_filename,'right-order-discussion.txt')
    def test_independent_gate(self):
        p=self.page;p.get_by_role('button',name='Examine a problem').click();p.locator('#case').fill('A school is considering using AI to write all essays for pupils.');p.locator('input[value=independent]').check();p.get_by_role('button',name='Begin reasoning').click();p.locator('#answer').wait_for();p.get_by_role('button',name='Next question').click();self.assertEqual(p.locator('.question-label').inner_text(),'Question 1 of 5')
        for i in range(5):
            p.locator('#answer').fill(f'Answer {i}: education should develop independent practical judgment.');p.get_by_role('button',name='Complete questions' if i==4 else 'Next question').click()
        p.locator('#followup').fill('A critic might object that different educational goals warrant different means.');p.get_by_role('button',name='Form your judgment').click();p.locator('#proposal').fill('Allow assistance only where it supports the educational objective.');p.locator('#why').fill('Learning requires exercising the intellectual capacities of the student.');p.locator('#confirmed').check();p.get_by_role('button',name='Save my independent reasoning').click();p.get_by_role('heading',name='Your reasoning is complete.').wait_for();self.assertIn('no live ai',p.locator('main').inner_text().lower());self.assertIn('Allow assistance',p.locator('#share-text').input_value())
    def test_bridges(self):
        p=self.page;p.get_by_role('button',name='Worldviews').click();p.locator('#worldview').select_option(label='Nationalist — Loyalty, national continuity, duties to compatriots');p.get_by_role('heading',name='Cicero').wait_for();p.get_by_role('button',name='Examine this question').click();self.assertTrue(p.locator('#case').input_value())
    def test_acknowledgement_gate(self):
        """First visit (no stored acknowledgement) is gated until the box is ticked and the button clicked."""
        gp=self.browser.new_page(viewport={'width':390,'height':844});errs=[];gp.on('pageerror',lambda e:errs.append(str(e)))
        try:
            gp.goto(self.url);cont=gp.get_by_role('button',name='Acknowledge & continue');cont.wait_for();self.assertTrue(cont.is_disabled());self.assertTrue(gp.locator('nav').is_hidden())
            gp.get_by_role('link',name='MIT License').wait_for();gp.get_by_role('link',name='Project Notice').wait_for()
            gp.locator('#ack-box').check();self.assertTrue(cont.is_enabled());cont.click()
            gp.get_by_role('heading',name='Think a hard case through').wait_for();self.assertEqual(gp.evaluate("localStorage.getItem('right-order-acknowledged')"),'1');self.assertEqual(errs,[])
        finally:
            gp.close()
if __name__=='__main__':unittest.main()
