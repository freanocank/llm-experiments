"""Model-free checks for corpus filtering and leakage protection."""

from itertools import combinations
from pathlib import Path
import tempfile
import unittest

from corpus_rules import annotate, family_text, leakage_groups, near_duplicate_edges, script_blocks, syntax_flags


class CorpusRulesTests(unittest.TestCase):
    def test_placeholder_multiplicity_and_icons(self):
        flags=syntax_flags('[name] [name] @gold! 50','[name] @silver! 50')
        self.assertIn('brackets_mismatch',flags)
        self.assertIn('icons_mismatch',flags)

    def test_markup_balancing_and_visible_numbers(self):
        self.assertEqual(syntax_flags('#P 50#! [actor.GetName]','#P 50#![actor.GetName]'),[])
        self.assertIn('visible_number_difference',syntax_flags('50 gold','60金币'))
        self.assertIn('target_markup_balance_review',syntax_flags('#P gold#!','#P 金币'))

    def test_template_family_retains_words(self):
        self.assertEqual(family_text('Restore 50 Health to [actor.GetName].'),family_text('Restore 60 Health to [other.GetName].'))
        self.assertNotEqual(family_text('Restore 50 Health.'),family_text('Remove 50 Health.'))

    def test_event_role_and_uncertainty(self):
        row={'key':'story.0100.a','source_file':'localization/english/events/demo.yml','source':'Let us leave this cursed place.','target':'我们离开这个被诅咒的地方吧。','alignment_method':'path_and_key'}
        result=annotate(row)
        self.assertEqual(result['text_type'],'event_choice')
        self.assertEqual(result['annotation_confidence'],'rule_based_not_semantic_certification')

    def test_script_comments_and_quoted_braces(self):
        script='namespace = story\nstory.0100 = { desc = story.0100.desc note = "ignore # { }" # comment\n trigger_event = { id = other.0200 } }'
        blocks=list(script_blocks(script))
        self.assertEqual(len(blocks),1)
        self.assertEqual(blocks[0][0],'story.0100')
        self.assertIn('other.0200',blocks[0][1])
        with self.assertRaises(ValueError):
            list(script_blocks('story.0100 = {'))

    def test_shared_localization_owner_connects_stories(self):
        rows=[{'segment_id':'a','key':'first.0100.a','source_file':'a.yml','source':'The knight has reached our gate.'},
              {'segment_id':'b','key':'second.0100.a','source_file':'b.yml','source':'Choose a different route through the town.'},
              {'segment_id':'c','key':'shared_description','source_file':'c.yml','source':'An unexpected guest interrupts your meal.'}]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=root/'events.txt'
            p.write_text('first.0100 = { desc = shared_description } second.0100 = { desc = shared_description }')
            groups,_,_,errors=leakage_groups(rows,[(root,p)])
        self.assertFalse(errors)
        self.assertEqual(len(set(groups.values())),1)

    def test_near_join_matches_brute_force(self):
        texts=['one two three four five six seven eight nine ten eleven twelve',
               'one two three four five six seven eight nine ten eleven thirteen',
               'zero one two three four five six seven eight nine ten eleven twelve',
               'we cross a distant mountain and watch the silent valley below',
               'we cross a distant mountain and watch the silent valley below today']
        grams=[set(zip(t.split(),t.split()[1:],t.split()[2:])) for t in texts]
        expected={tuple(sorted((a,b))) for a,b in combinations(range(len(texts)),2) if len(grams[a]&grams[b])/len(grams[a]|grams[b])>=.75}
        actual={tuple(sorted((a,b))) for a,b,_ in near_duplicate_edges(texts)}
        self.assertEqual(actual,expected)

    def test_cross_file_script_links_and_transitive_groups(self):
        rows=[{'segment_id':'a','key':'story.0100.desc','source_file':'a.yml','source':'The sky is bright over the forest.'},
              {'segment_id':'b','key':'story.0100.a','source_file':'a.yml','source':'We should leave the valley at once.'},
              {'segment_id':'c','key':'other.0200.desc','source_file':'c.yml','source':'A very different event happens inside the castle.'},
              {'segment_id':'d','key':'unrelated','source_file':'d.yml','source':'Magic costs a little more than gold.'}]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=root/'events.txt'
            p.write_text('story.0100 = { trigger_event = { id = other.0200 } }')
            groups,_,_,errors=leakage_groups(rows,[(root,p)])
        self.assertFalse(errors)
        self.assertEqual(groups['a'],groups['b'])
        self.assertEqual(groups['b'],groups['c'])
        self.assertNotEqual(groups['c'],groups['d'])


if __name__=='__main__':
    unittest.main()
