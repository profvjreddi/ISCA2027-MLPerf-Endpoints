
<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
<html lang="en-US" xml:lang="en-US" xmlns="http://www.w3.org/1999/xhtml">
<head>
	<meta http-equiv="Content-Type" content="text/html;charset=utf-8" />
	<title>TPC - Benchmark Status Report</title>
    <script language="JavaScript" src="http://www.tpc.org/tpc_common_library/nav.js" type="text/javascript"></script>
	<link rel="STYLESHEET" type="text/css" href="http://www.tpc.org/tpc_common_library/css/main.css"/>
</head>

<body><a name="top" />
    <table width="100%" border="0" cellpadding="0" cellspacing="0">
    <!-- *****************************************************************************************************************	-->
<!-- 													            													                                                    -->
<!-- File: public_header.inc - header for public website			                                                          -->
<!-- 													            													                                                    -->
<!-- *****************************************************************************************************************  -->
<tr>
  <td colspan="8" height="79">
    <table width="100%" cellpadding="0" border="0" cellspacing="0">
      <tr>
        <td align="left">
          <a href="/default5.asp"><img id="tpc-logo-left" src="/tpc_common_library/images/logo/TPC-reg.gif" width="110" height="60" alt="TPC" border="0" /></a>
        </td>
        <td align="right">
          <img id="tpc-logo-right" src="/tpc_common_library/images/hdr_photo.jpg" width="700" height="60" alt="photo" border="0" />
        </td>
      </tr>
      <tr>
        <td id="tabledata" bgcolor="#336699" class="white" colspan="8" align="center">The TPC defines transaction processing and database benchmarks and delivers trusted results to the industry</td>
      </tr>
    </table>

    <table width="100%">
      <!-- Search -->
      <tr class="color01">
        <td width="70%"></td>
        <td align="right" width="15%">
              <a href="/searchengine/PublicSite/publicsearch.html" class="navhdr">&nbsp;&nbsp;&nbsp;&nbsp;Document Search&nbsp;&nbsp;&nbsp;&nbsp;</a>
        </td>
        <td align="right" width="15%">
          <a href="/Members_Only/TPCWiki/doku.php" class="navhdr">
            &nbsp;&nbsp;&nbsp;&nbsp;Member Login&nbsp;&nbsp;&nbsp;&nbsp;<br /></a>
        </td>
      </tr>
    </table>
  </td>
</tr>

    <tr valign="top">
	    <td rowspan="2" height="100%" width="10" class="color01"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="5" alt=""/></td>
	    <td rowspan="2" width="145" class="color01"> 
        <!-- *****************************************************************************************************************	-->
<!-- 													            													                                                    -->
<!-- File: public_nav.inc - left navbar for public website			                                                        -->
<!-- 													            													                                                    -->
<!-- 																												   	                                                        -->
<!-- 																											     	                                                        -->
<!-- AEH 2015/08/19 - Re-Arrange BM section                                                                             -->
<!-- AEH 2013/08/06 - Do not display benchmark results for tpc-c, tpc-e and tpc-h                                       -->
<!-- AEH 2010/04/21 - remove empty row (line 2)											                                                    -->
<!-- *****************************************************************************************************************  -->
<table border="0" cellpadding="0" cellspacing="3" width="150" onkeyup="leftnav_keyup();">

<!--  <span class="nav-group">
    page: &#160;StatusReport<br />
    navexpand: &#160;aboutTPC<br />    
    Home: &#160;<br /><br />
  </span>
-->

  <!-- Home -->
  <tr>
    <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
    <td width="141">
      <a href="/default5.asp" class="navhdr">Home</a><br />
      
	  </td>
  </tr>


 <!-- About the TPC -->
<tr>
	<td valign="top">
		<a href="JavaScript:void(0);" onclick="return ToggleDisplay(maboutbtn, maboutitems);">
			
        <img src="/tpc_common_library/images/nav_plus.gif" height="9" width="9" id="maboutbtn" class="clsimgbutton" alt="" border="0" />
      
		</a>
	</td>
	<td valign="top">
		<a href="/information/about/history5.asp" class="navhdr">About the TPC</a><br />
		<div id="maboutitems" class="navitem">
      <script type="text/javascript">maboutitems.style.display='none';</script><a href="/information/who/whoweare5.asp">Who We Are</a><br /><a href="/information/about/contact5.asp">Contact Us</a><br /><a href="/information/privacy5.asp">Privacy Policy</a><br /><a href="/information/about/mailinglist_signup5.asp">Stay Connected</a><br /><a href="/information/about/press5.asp">Press</a><br /><a href="/information/about/faq-generic5.asp">TPC FAQ</a><br /><a href="/information/about/history5.asp">History</a><br />
      <hr/>
    </div>
	</td>
</tr>

<tr>
  <!-- Benchmarks -->
  <td valign="top">
      <a href="JavaScript:void(0);" onclick="return ToggleDisplay(mbenchbtn, mbenchitems);">
      	
          <img src="/tpc_common_library/images/nav_plus.gif" height="9" width="9" id="mbenchbtn" class="clsimgbutton" alt="" border="0" />
        
      </a>
  </td>
  <td valign="top">
 	<a href="/information/benchmarks5.asp" class="navhdr">Benchmarks</a><br />
	<div id="mbenchitems" class="navitem">
      <script type="text/javascript">mbenchitems.style.display='none';</script>
      <div class="navsubitem">Enterprise BMs</div>		
      <a href="/tpcc/default5.asp">TPC-C</a><br /><a href="/tpcdi/default5.asp">TPC-DI</a><br /><a href="/tpcds/default5.asp">TPC-DS</a><br /><a href="/tpce/default5.asp">TPC-E</a><br /><a href="/tpch/default5.asp">TPC-H</a><br /><a href="/tpcvms/default5.asp">TPC-VMS</a><br />
      <hr /><div class="navsubitem">Express BMs</div>
      <a href="/tpcx-bb/default5.asp">TPCx-BB</a><br /><a href="/tpcx-hci/default5.asp">TPCx-HCI</a><br /><a href="/tpcx-hs/default5.asp">TPCx-HS</a><br /><a href="/tpcx-iot/default5.asp">TPCx-IoT</a><br /><a href="/tpcx-v/default5.asp">TPCx-V</a><br />
              <hr /><div class="navsubitem">Common Specifications</div>
      <a href="/pricing/default5.asp">TPC-Pricing</a><br /><a href="/tpc_energy/default5.asp">TPC-Energy</a><br />
      
      <!-- <hr /><div class="navsubitem">Under Development</div> -->
      
      <hr /><div class="navsubitem">Obsolete BMs</div>
      <a href="/tpca/default5.asp">TPC-A</a><br /><a href="/tpc_app/default5.asp">TPC-App</a><br /><a href="/tpcb/default5.asp">TPC-B</a><br /><a href="/tpcd/default5.asp">TPC-D</a><br /><a href="/tpcr/default5.asp">TPC-R</a><br /><a href="/tpcw/default5.asp">TPC-W</a><br />

      <hr /><div class="navsubitem"><a href="/information/other/submit_results5.asp">Submission Checklist</a></div>
      <hr/>       
	</div>
  </td>
</tr>

  <!-- Newsletter -->
  <tr>
    <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
    <td width="141">
      <a href="/reports/status/default5.asp" class="navhdr">&nbsp;Newsletter</a><br />
	  </td>
  </tr>

    <!-- Join -->
    <tr>
      <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
      <td width="141">
        <a href="/information/about/join5.asp" class="navhdr">&nbsp;Join the TPC</a><br />
      </td>
    </tr>



    <!-- Downloads -->
  <tr>
    <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
    <td width="141">
      <a href="/TPC_Documents_Current_Versions/current_specifications5.asp" class="navhdr">&nbsp;Downloads</a><br />
	  </td>
  </tr>
  

  <!-- Technical Articles -->
  <tr>
	<td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
	<td width="141">
		<a href="/information/other/techarticles5.asp" class="navhdr">&nbsp;Technical Articles</a><br />
	</td>
</tr>


 <!-- TPCTC -->
<tr>
  <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
  <td width="141"><a href="/tpctc/default5.asp" class="navhdr">&nbsp;TPCTC</a><br /></td>
</tr>

  <!-- Performance Pulse -->
<tr>
  <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
  <td width="141"><a target="new" href="/information/performance_pulse5.asp" class="navhdr">&nbsp;Performance-Pulse</a><br /></td>
</tr>

<tr>
	<td><p></p></td>
</tr>

<!--
  <tr>
    <td colspan="2">
      <br /><br />
      <span class="nav-group">
        page: &#160;StatusReport                <br />
        navexpand: &#160;aboutTPC      <br />
      </span>
    </td>
  </tr>

-->

</table>
   </td>
    	<td rowspan="2" width="1" class="color02"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="1" border="0" alt=""/></td>
	    <td rowspan="2" width="10"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="10" border="0" alt=""/></td>
	    <td width="693"> 
        <!-- BEGIN CONTENT AREA -->
           <table width="100%" border="0" cellpadding="0" cellspacing="0">
           <tr>
                <td><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" height="10" border="0" alt=""/></td>
    	   </tr><tr>
			    <td width="100%" valign="top">
			        <table border="0" cellpadding="0" cellspacing="0">
                    <tr> 

<!--   Begin of dynamic text    -->

                        <td><h1>TPC Benchmark Status<br />January 2013</h1></td>
                    </tr><tr> 
                        <td class="yellow">Overview</td>
                    </tr><tr> 
                        <td class="BodyText"> <p><em>Published about 4 times per year, the TPC Benchmark Status Report is a digest of the activities of the TPC and its technical subcommittees.</em></p>
                            <p><i><em>The TPC held meetings on August 24th in Dreieich Germany, and November 8th in Burlingame, California. The <a href="#TPCVMS">TPC-VMS</a> specification was approved as a benchmark standard. The TPC welcomed back the TPC-DI (formerly ETL) benchmark development. The TPC&rsquo;s fourth <a href="#TPCTC">Technology Conference, TPCTC 2012</a>, was held  in conjunction with the annual conference on Very Large Databases (VLDB), in                                   Istanbul, Turkey.</em>
                      </i></p>
                            <p></p><p>&nbsp;</p></td>
                    </tr>
            <tr>
            <td><h1>Current Benchmarks</h1></td>
            </tr>
           
                     <tr> 
                        <td class="yellow"><a name="TPCC" id="TPCC"></a>TPC-C</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>The TPC-C Maintenance Subcommittee had no outstanding issues to discuss. The subcommittee continues to monitor the benchmark, along with any TAB interpretations and rulings, for discussion and possible inclusion in future versions of the TPC-C specification.</p>
<p>&nbsp;</p></td>
            </tr>
                                <tr> 
                        <td class="yellow"><a name="TPCDS" id="TPCDS"></a>TPC-DS</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>The TPC-DS Maintenance Subcommittee worked on refining the <a href="http://www.tpc.org/tpcds/">TPC-DS specification</a>, correcting minor errors, and making editorial changes which will be brought forward in an upcoming revision.</p>
                      <p>&nbsp;</p></td>
            </tr><tr> 
                        <td class="yellow"><a name="TPCE" id="TPCE"></a>TPC-E</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>The TPC-E Maintenance Subcommittee has made some minor enhancements to the EGen code to improve platform support, made some editorial changes to the specification, and is reviewing and extending the development of the unit test framework for EGen.</p>
                      <p>&nbsp;</p></td>
            </tr><tr> 
                        <td class="yellow"><a name="TPCH" id="TPCH"></a>TPC-H</td>
                    </tr><tr> 
                      <td valign="top" class="BodyText">                
                        <p>The TPC-H Maintenance Subcommittee had no outstanding issues to discuss. The subcommittee continues to monitor the benchmark, along with any TAB interpretations and rulings, for discussion and possible inclusion in future versions of the TPC-H specification.</p>
                      <p>&nbsp;</p></td>
            </tr>
<tr> 
                        <td class="yellow"><a name="TPCVMS" id="TPCVMS"></a>TPC-VMS</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>The TPC approved by mail ballot version 1.0.0 of the <a href="http://www.tpc.org/tpcvms/">TPC-VMS Benchmark</a> specification. TPC-VMS specifies the rules and methodology for measuring and reporting TPC-C, TPC-E, TPC-H and TPC-DS metrics running in a Virtualized Environment. </p>
                      <p>&nbsp;</p></td>
            </tr>            <tr>
            <td><h1>Benchmarks Under Development</h1></td>
            </tr>
           
                    <tr> 
                        <td class="yellow"><a name="TPCDI" id="TPCDI"></a>TPC-DI</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>Data Integration (DI), also known as ‘ETL’, is the analysis, combination, and transformation of data from a variety of sources and formats into a unified data model representation. Data Integration is a key element of data warehousing, application integration, and business analytics solutions.  The variety and volume of data is always increasing and performance of data integration systems is critical. However, there has been no industry standard for measuring and comparing the performance of DI systems. </p>
                            <p>The TPC has re-established the TPC-ETL subcommittee, renamed to TPC-DI to develop a DI benchmark. The TPC-DI benchmark subcommittee has been formed and is continuing the development of the specification and data generator. Two sample implementations have been created and initial runs performed.</p>
                      <p>&nbsp;</p></td>
                    </tr><tr> 
                        <td class="yellow"><a name="TPCV" id="TPCV"></a>TPC-V</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>The TPC-V development subcommittee has been making progress in developing an end-to-end reference benchmarking kit, which can now run transactions on multiple databases in multiple VMs on a virtualized server. A new draft version of the specification has been approved.</p>
                            <p>&nbsp;</p></td>
                    </tr><tr>

            <td><h1>Specifications Common to All Benchmarks</h1></td>
            </tr>
           
                    <tr> 
                        <td class="yellow"><a name="Energy" id="Energy"></a>TPC-Energy</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                      <p>The TPC Energy subcommittee updated the EMSC code to version 1.5.0 while the TPC-Energy specification is now revision 1.50. </p>
                      <p>&nbsp;</p></td>
            </tr>
                    <tr> 
                        <td class="yellow"><a name="Pricing" id="Pricing"></a>Pricing Specification</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                      <p>The current TPC Price Specification is  Version 1.7.0 which includes minor enhancements to recognize use of storage devices other than rotating disks and to recognize that pricing rules apply to results that are in an active state on the TPC results list. All prior active results are considered to be comparable to those published under revision 1.7. </p>
                      <p>&nbsp;</p></td>
            </tr><tr>
            <td><h1>Other TPC Activities</h1></td>
            </tr>
           
                    <tr> 
                        <td class="yellow"><a name="TPCTC" id="TPCTC"></a>TPC Technology Conference</td>
                    </tr><tr> 
                        <td valign="top" class="BodyText">                
                            <p>The TPC had a very successful  <a href="http://www.tpc.org/tpctc/tpctc2012">TPCTC 2012</a> conference in conjunction with <a href="http://www.vldb2012.org/">VLDB2012</a> in Istanbul, Turkey. The proceedings of the workshop will be available at the end of 2012.</p>
                            <p>The TPC has approved the <a href="http://www.tpc.org/tpctc/tpctc2013/">2013 edition</a> in conjunction with <a href="http://www.vldb.org/2013/">VLDB2013</a> and issued a call for papers for the workshop which will be held on August 26, 2013. With this conference, the fifth in the series, the TPC encourages researchers and industry experts to submit novel ideas and methodologies in performance evaluation, measurement, and characterization. Topics of interest include, but are not limited to: </p>
                            <ul>
                              <li>Big Data Appliances </li>
                              <li>Cloud Computing </li>
                              <li>In-memory databases </li>
                              <li>Social media infrastructure </li>
                              <li>Business intelligence </li>
                              <li>Complex event processing </li>
                              <li>Database optimizations </li>
                              <li>Green computing </li>
                              <li>Disaster tolerance and recovery </li>
                              <li>Energy and space efficiency </li>
                              <li>Hardware innovations </li>
                              <li>Data Integration </li>
                              <li>Hybrid workloads </li>
                              <li>Virtualization </li>
                              <li>Lessons learned in practice using TPC workloads</li>
                              <li> Enhancements to TPC workloads</li>
                            </ul>
                            <p>Abstracts are due on June 8 and papers on June 15, 2013.</p>
                      <p>&nbsp;</p></td>
                   
<!--   End of dynamic text    -->

                  </tr><tr>
                        <td class="yellow">All Benchmark Status Reports</td>
                    </tr><tr>
                        <td class="BodyText">
	<ul class="squareblk">
<li>
      2015:
      <a href="BS-2015-05.asp">May</a> /
      <a href="BS-2015-11.asp">November</a>
    </li>
	
<li>
      2014:
      <a href="BS-2014-07.asp">July</a> /
      <a href="BS-2014-11.asp">November</a>

    </li>
<li>
      2013:
      <a href="BS-2013-01.asp">January</a> /
<a href="BS-2013-03.asp">March</a> /
<a href="BS-2013-05.asp">May</a> /
<a href="BS-2013-11.asp"> November </a>
    </li>    
<li>
      2012:
      <a href="BS-2012-06.asp">June</a>

    </li>
		<li>
      2011:
      <a href="BS-2011-05.asp">May</a> /
      <a href="BS-2011-08.asp">August</a> /
      <a href="BS-2011-11.asp">November</a>
    </li>
		<li>2010: 
			<a href="BS-2010-04.asp">April</a> /
			<a href="BS-2010-05.asp">May</a> /
			<a href="BS-2010-07.asp">July</a> /
			<a href="BS-2010-11.asp">November</a> 			
 		</li>
		<li>2009: 
			<a href="BS-2009-01.asp">January</a> /			
			<a href="BS-2009-04.asp">April</a> /
			<a href="BS-2009-06.asp">June</a> / 
			<a href="BS-2009-11.asp">November</a>
 		</li>
		<li>2008: 
			<a href="BS-2008-02.asp">February</a> /
			<a href="BS-2008-11.asp">November</a>
		</li>
		<li>2007: 
			<a href="BS-2007-02.asp">February</a> /
  			<a href="BS-2007-04.asp">April</a> /  
			<a href="BS-2007-06.asp">June</a> /  
			<a href="BS-2007-09.asp">September</a> /  
			<a href="BS-2007-10.asp">October</a>  
		</li>
		<li>2006: 
			<a href="BS-2006-02.asp">February</a> / 
			<a href="BS-2006-04.asp">April</a> / 
			<a href="BS-2006-06.asp">June</a> /
			<a href="BS-2006-08.asp">August</a> /
                        <a href="BS-2006-10.asp">October</a> /
			<a href="BS-2006-12.asp">December</a>
		</li>
		<li>2005: 
			<a href="BS-2005-02.asp">February</a> /
			<a href="BS-2005-04.asp">April</a> / 
			<a href="BS-2005-05.asp">May</a> / 
			<a href="BS-2005-08.asp">August</a> / 
			<a href="BS-2005-09.asp">September</a> / 
			<a href="BS-2005-12.asp">December</a>
		</li>
		<li>2004: 
			<a href="BS-2004-02.asp">February</a> /
			<a href="BS-2004-03.asp">March</a> / 
			<a href="BS-2004-06.asp">June</a> /
			<a href="BS-2004-08.asp">August</a> /
			<a href="BS-2004-10.asp">October</a> /
			<a href="BS-2004-11.asp">November</a>
		</li>
		<li>2003: 
			<a href="BS-2003-01.asp">January</a> /
			<a href="BS-2003-03.asp">March</a> /
			<a href="BS-2003-05.asp">May</a> /
			<a href="BS-2003-08.asp">August</a> /
			<a href="BS-2003-10.asp">October</a> /
			<a href="BS-2003-12.asp">December</a>
		</li>
		<li>2002: 
			<a href="BS-2002-01.asp">January</a> /
			<a href="BS-2002-03.asp">March</a> /
			<a href="BS-2002-05.asp">May</a> /
			<a href="BS-2002-09.asp">September</a> /
			<a href="BS-2002-11.asp">November</a>
		</li>
		<li>2001: 
			<a href="BS-2001-03.asp">March</a> /
			<a href="BS-2001-05.asp">May</a> /
			<a href="BS-2001-07.asp">July</a> /
			<a href="BS-2001-09.asp">September</a> /
			<a href="BS-2001-11.asp">November</a>
		</li>
		<li>2000: 
			<a href="BS-2000-04.asp">April</a> /
			<a href="BS-2000-06.asp">June</a> /
			<a href="BS-2000-08.asp">August</a> /
			<a href="BS-2000-10.asp">October</a> /
			<a href="BS-2000-12.asp">December</a>
		</li>
		<li>1999:
			<a href="BS-1999-01.asp">January </a> /
			<a href="BS-1999-03.asp">March </a> /
			<a href="BS-1999-05.asp">May </a> /
			<a href="BS-1999-07.asp">July </a> /
			<a href="BS-1999-09.asp">September </a> /
			<a href="BS-1999-11.asp">November </a> /
			<a href="BS-1999-12.asp">December </a>
		</li>
		<li>1998: 
			<a href="BS-1998-11.asp">November</a>
		</li>
	</ul>
</td>

				    </tr>
                    </table>
			    </td>
		    </tr><tr>
                <td>&#160;</td>
            </tr>
	        </table>
		<!-- END CONTENT AREA -->
        </td>
	    <td rowspan="2" width="5" align="left"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="5" border="0" alt=""/></td>
    </tr>
    </table>

  <table width="100%" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td width="20%">
        <!-- *******************************************************************************************************************************-->
<!-- TPC Standard Certifications for HTML4 and CSS2                                                                                 -->
<!--                                                                                                                                --> 
<!-- 2014-02-07 AEH Created                                                                                                         -->
<!-- *******************************************************************************************************************************-->
<!-- BEGIN W3C Certification -->
  <p>
    <a href="http://validator.w3.org/check?uri=referer"><img src="http://www.w3.org/Icons/valid-xhtml10" alt="Valid XHTML 1.0 Transitional" height="31" width="88" /></a>
    <a href="http://jigsaw.w3.org/css-validator/check/referer"><img style="border:0;width:88px;height:31px" src="http://jigsaw.w3.org/css-validator/images/vcss" alt="Valid CSS!" /></a>
  </p>
<!-- END W3C Certification -->
    </td>
    <td align="center" class="copyright" width="65%">&#169;2001-2019 TPC.&#160;All rights reserved. Web-Design and Maintenance by <a href="http://www.HoteaSolutions.com" target="new">Hotea Solutions</a></td>
    <td align="center" width="15%">&#160;&#160;
      <span class="socialmedialogo">
        <a href="https://www.facebook.com/TPCbenchmarks/" title="Facebook"><img src="/tpc_common_library/images/facebook-logo.png" alt="Facebook" /></a>&#160; &#160; &#160;
      </span>
      <span class="socialmedialogo">
        <a href="https://www.linkedin.com/company/tpcbenchmarks/"  title="LinkedIn"><img src="/tpc_common_library/images/linkedin-logo.png" alt="LinkedIn" /></a>&#160; &#160; &#160;
      </span>
      <span class="socialmedialogo">
        <a href="https://twitter.com/TPCBenchmarks" title="Twitter"><img src="/tpc_common_library/images/twitter-logo.png" alt="Twitter" /></a>&#160; &#160; &#160;
      </span>
    </td>
  </tr>
  </table>

<!-- BEGIN W3C Certification -->
  <p>
    <a href="http://validator.w3.org/check?uri=referer"><img src="http://www.w3.org/Icons/valid-xhtml10" alt="Valid XHTML 1.0 Transitional" height="31" width="88" /></a>
    <a href="http://jigsaw.w3.org/css-validator/check/referer"><img style="border:0; width:88px; height:31px" src="http://jigsaw.w3.org/css-validator/images/vcss" alt="Valid CSS!" /></a>
  </p>
<!-- END W3C Certification -->

<!-- BEGIN Google Analytics for andreas.hotea@gmail.com -->
<script type="text/javascript">
	var gaJsHost = (("https:" == document.location.protocol) ? "https://ssl." : "http://www.");
	document.write(unescape("%3Cscript src='" + gaJsHost + "google-analytics.com/ga.js' type='text/javascript'%3E%3C/script%3E"));
</script>
<script type="text/javascript">
	try {
	var pageTracker = _gat._getTracker("UA-9119652-12");
	pageTracker._trackPageview();
	} 
	catch(err) {}
</script>
<!-- END Google Analytics -->


</body>
</html>



