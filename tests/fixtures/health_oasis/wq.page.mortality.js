// wwwroot/js/wq-page-mortality.js
(function (window, document, $) {
    "use strict";

    var root = document.getElementById('wq-root');
    var page = root ? String(root.getAttribute('data-wq-page') || '').toLowerCase() : '';
    if (page !== 'mortality') return;

    window.WQ = window.WQ || {};
    window.WQ.pageNS = "mortality";

    window.WQ.catalog = Object.assign({}, window.WQ.catalog || {}, {
        measures: "data/measures.json",
        times: "data/times.json",
        geographies: "data/geographies.json",
        ages: "data/ages.json",
        causes: "data/causes.json",
        races: "data/races.json",
        ethnicities: "data/ethnicities.json",
        sexes: "data/sexes.json",
        educations: "data/educations.json",
        ses: "data/ses.json"
    });

    // IMPORTANT: set explicitly for this page (do NOT use "||")
    window.WQ.getDataUrl = window.WQ.appUrl("Mortality/GetData");

    // CRITICAL: Mortality code calls appUrl(...) early for geographies.json,
    // so ensure window.appUrl exists now (before your pasted mortality.js executes).
    window.appUrl = window.appUrl || window.WQ.appUrl;

    // ─────────────────────────────────────────────────────────────
    // PASTE YOUR ENTIRE EXISTING mortality.js CONTENT BELOW THIS LINE
    // (and remove the separate <script src="~/js/mortality.js"></script> reference)
    // ─────────────────────────────────────────────────────────────

    /* === BEGIN PASTED mortality.js === */

    // wwwroot/js/mortality.js
    $(function () {
        WQPage.init({
            feedbackPage: 'Mortality',
            getDataUrl: window.WQ && window.WQ.getDataUrl,

            // Dim maps used for row header label mapping + title building
            dimMaps: [
                { mapKey: 'Age', sel: '#lstAge' },
                { mapKey: 'Race', sel: '#lstRace' },
                { mapKey: 'Ethnicity', sel: '#lstEthnicity' },
                { mapKey: 'Sex', sel: '#lstSex' },
                { mapKey: 'Education', sel: '#lstEducation' },
                { mapKey: 'SES Vulnerability', sel: '#lstSES' },
                { mapKey: 'Cause', sel: '#lst1' }
            ],

            // Title definition (shared logic; mortality behavior preserved)
            title: {
                includeMeasures: true,
                dims: [
                    { listSel: '#lstAge', mapKey: 'Age', valuesKey: 'Ages', stratifyKey: 'stratifyAge', compressAge: true },
                    { listSel: '#lst1', mapKey: 'Cause', valuesKey: 'CauseTypes', stratifyKey: 'stratifyCause' },
                    { listSel: '#lstRace', mapKey: 'Race', valuesKey: 'Race', stratifyKey: 'stratifyRace' },
                    { listSel: '#lstEthnicity', mapKey: 'Ethnicity', valuesKey: 'Ethnicity', stratifyKey: 'stratifyEthnicity' },
                    { listSel: '#lstSex', mapKey: 'Sex', valuesKey: 'Sex', stratifyKey: 'stratifySex' },
                    { listSel: '#lstEducation', mapKey: 'Education', valuesKey: 'Education', stratifyKey: 'stratifyEducation' },
                    { listSel: '#lstSES', mapKey: 'SES Vulnerability', valuesKey: 'SES', stratifyKey: 'stratifySES', suffix: 'SES Vulnerability' }
                ]
            },
            titlePostProcess: function (title) {
                // Preserve your existing SES spacing fix
                return String(title || '').replace(/(\S)(SES Vulnerability\b)/g, '$1 $2');
            },

            rowDimsBuilder: function (p) {
                const rowDims = ['Geography'];
                if ((p.Race || []).length > 1) rowDims.push('Race');
                if ((p.CauseTypes || []).length > 1 && p.stratifyCause) rowDims.push('Cause');
                if ((p.Ages || []).length > 1 && p.stratifyAge) rowDims.push('Age');
                if ((p.Sex || []).length > 1) rowDims.push('Sex');
                if ((p.Ethnicity || []).length > 1) rowDims.push('Ethnicity');
                if ((p.Education || []).length > 1 && p.stratifyEducation) rowDims.push('Education');
                if ((p.SES || []).length > 1 && p.stratifySES) rowDims.push('SES Vulnerability');
                return rowDims;
            },

            updateControlVisibility: function () {
                const measures = $('#lstMeasure').val() || [];

                const disableAge = measures.some(measure => measure.includes('Age-Adjusted'));
                $('#drpAgeType').prop('disabled', disableAge);
                $('#lstAge').prop('disabled', disableAge);
                if (disableAge) {
                    $('#drpAgeType').prop('selectedIndex', 0);
                    const firstAge = $('#lstAge option:first').val();
                    if (firstAge !== undefined) $('#lstAge').val([firstAge]);
                }
                $('#drpAgeType, #lstAge').closest('.control-item').toggleClass('disabled', disableAge);

                const hideEduSes = measures.some(m => /rate|ratio|Significance/i.test(m));
                $('#lstEducation').prop('disabled', hideEduSes);
                $('#lstSES').prop('disabled', hideEduSes);
                if (hideEduSes) {
                    const firstEdu = $('#lstEducation option:first').val();
                    if (firstEdu !== undefined) $('#lstEducation').val([firstEdu]);
                    const firstSES = $('#lstSES option:first').val();
                    if (firstSES !== undefined) $('#lstSES').val([firstSES]);
                }
                $('#lstEducation, #lstSES').closest('.control-item').toggleClass('disabled', hideEduSes);
            },

            // Keep your page-specific welcome HTML
            welcomeHtml: `
<div class="empty-box">
  <div class="empty-title">OASIS Data Table Tool - Mortality Statistics</div>
  <div class="empty-subtitle">Make your selections and <strong>Get Data</strong>.</div>
  <ul class="empty-tips">
    <li>Create tables of mortality counts and rates by age, race, sex, cause, ethnicity and county for 1994-latest year available.</li>
    <li>Multiple selections can be made by holding down the Control or Shift keys. Use Shift key to select a continuous range of values or use Ctrl key to select multiple individual values.</li>
    <li>The source of these data is Death Certificates reported to the Georgia Office of Vital Records, and represent Georgia residents whether the death occurred in Georgia or elsewhere. The data within serve as the official mortality statistics of Georgia. Reported causes of death are based on the Underlying Cause: that which initiated the events leading to death. Assignment of underlying cause is performed by the National Center for Health Statistics (NCHS) and uses ICD10 since 1999.</li>
  </ul>
  <a class="kdi" href="/dtt/content/KDIMort.htm" target="_blank">
    <strong>IMPORTANT NOTICE ABOUT KNOWN DATA ISSUES - PLEASE REVIEW THIS BEFORE USING THIS TOOL</strong>
  </a>
</div>`,

            // If you use this reset event elsewhere, keep it configurable
            resetEventNamespace: 'app:controlsReset.mort',

            buildGetDataPayload: function () {
                return {
                    GeoType: $('#drpGeoType option:selected').text(),
                    Geographies: $('#lstGeo').val() || [],
                    Times: $('#lstTime').val() || [],
                    Measure: $('#lstMeasure').val() || [],
                    AgeType: $('#drpAgeType option:selected').text(),
                    Ages: $('#lstAge').val() || [],
                    Race: $('#lstRace').val() || [],
                    Education: $('#lstEducation').val() || [],
                    Ethnicity: $('#lstEthnicity').val() || [],
                    Sex: $('#lstSex').val() || [],
                    CauseTypes: $('#lst1').val() || [],
                    CauseParentFirstItem: $('#lst1 option:first').val() || '',
                    CauseSource: $('#drp1 option:selected').text(),
                    SES: $('#lstSES').val() || [],
                    // Mortality: always treated as checked
                    stratifyCause: true,
                    stratifyAge: $('#chkStratifyAge').prop('checked'),
                    stratifyRace: $('#chkStratifyRace').prop('checked'),
                    stratifySex: $('#chkStratifySex').prop('checked'),
                    stratifyEducation: $('#chkStratifyEducation').prop('checked'),
                    stratifyEthnicity: $('#chkStratifyEthnicity').prop('checked'),
                    stratifySES: $('#chkStratifySES').prop('checked')
                };
            },

            buildSavePayload: function () {
                return {
                    Measure: $('#lstMeasure').val() || [],
                    MappingUnit: $('#drpMappingUnit').val(),
                    GeoType: $('#drpGeoType').val(),
                    Geographies: $('#lstGeo').val() || [],
                    Times: $('#lstTime').val() || [],
                    AgeType: $('#drpAgeType').val(),
                    StratifyAge: $('#chkStratifyAge').is(':checked'),
                    Ages: $('#lstAge').val() || [],
                    CauseSource: $('#drp1').val(),
                    StratifyCause: true,
                    CauseCategory: $('#drp2').val(),
                    CauseTypes: $('#lst1').val() || [],
                    Race: $('#lstRace').val() || [],
                    Ethnicity: $('#lstEthnicity').val() || [],
                    Sex: $('#lstSex').val() || [],
                    StratifyEducation: $('#chkStratifyEducation').is(':checked'),
                    Education: $('#lstEducation').val() || [],
                    StratifySES: $('#chkStratifySES').is(':checked'),
                    SES: $('#lstSES').val() || [],
                    ClassificationScheme: $('#drpClassificationScheme').val(),
                    NumberOfDataClasses: $('#drpNumberOfDataClasses').val(),
                    ColorScheme: $('#drpColorSchemes').val(),
                    ShowTrendableMaps: $('#chkTrend').is(':checked')
                };
            }
        });

        // Export stays page-specific only by config
        WQPage.wireExport({
            filenamePrefix: 'mortality',
            topTitleFallback: 'Mortality Data Table Tool',
            logoUrl: '/images/dphFooter.png',
            disclaimerLines: [
                'Rates based on fewer than 5 events are suppressed and shown as *.',
                'N/A Rates indicate that no population exists for the query selected.',
                'Counties are listed in alphabetical/FIPS order. If copying/pasting into another spreadsheet of data by county name, beware that DeKalb, McIntosh, McDuffie may be in a different order.'
            ]
        });
    });

    /* === END PASTED mortality.js === */

    // Re-add ExportXlsx wiring here (guarded so load order won't break)
    $(function () {
        if (!(window.ExportXlsx && ExportXlsx.wireButton)) return;

        ExportXlsx.wireButton('.btnExport', function () {
            const geoTypeText = ($('#drpGeoType option:selected').text() || '').toLowerCase();

            const hasCountyRows = $('#dataTable tbody td.geo-cell').filter(function () {
                const f = (this.dataset && this.dataset.fips) || this.getAttribute('data-fips') || '';
                return /^\d{5}$/.test(f);
            }).length > 0;

            const includeFips = geoTypeText.includes('counties') && hasCountyRows;

            return {
                tableSelector: '#dataTable table',
                topTitle: ($('#dataTitle').text() || 'Mortality Data Table Tool').trim(),
                logoUrl: '/images/dphFooter.png',
                disclaimerLines: [
                    'Rates based on fewer than 5 events are suppressed and shown as *.',
                    'N/A Rates indicate that no population exists for the query selected.',
                    'Counties are listed in alphabetical/FIPS order. If copying/pasting into another spreadsheet of data by county name, beware that DeKalb, McIntosh, McDuffie may be in a different order.'
                ],
                filenamePrefix: 'mortality',
                includeFips
            };
        });
    });

})(window, document, jQuery);
